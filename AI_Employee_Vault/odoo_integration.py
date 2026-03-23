#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Odoo Integration - Gold Tier Feature

Integrates with Odoo Community Edition for accounting operations.
Uses Odoo's JSON-RPC API for:
- Creating invoices
- Recording payments
- Fetching accounting data
- Generating financial reports

Setup Requirements:
1. Install Odoo Community Edition (local or cloud VM)
2. Enable JSON-RPC API
3. Create API user with accounting permissions
4. Store credentials in .env.odoo

Usage:
    python odoo_integration.py create-invoice --partner "Client Name" --amount 1000
    python odoo_integration.py record-payment --invoice INV/2026/001 --amount 1000
    python odoo_integration.py fetch-transactions --days 30
"""

import os
import sys
import json
import requests
from pathlib import Path
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from dotenv import load_dotenv

load_dotenv()


class OdooIntegration:
    """Integration with Odoo Community Edition."""

    def __init__(self, vault_path: str):
        """
        Initialize Odoo integration.

        Args:
            vault_path: Path to the Obsidian vault root
        """
        self.vault_path = Path(vault_path).resolve()
        self.accounting_dir = self.vault_path / 'Accounting'
        self.logs_dir = self.vault_path / 'Logs'
        self.pending_approval = self.vault_path / 'Pending_Approval'

        # Ensure directories exist
        for directory in [self.accounting_dir, self.logs_dir, self.pending_approval]:
            directory.mkdir(parents=True, exist_ok=True)

        # Odoo configuration
        self.odoo_url = os.getenv('ODOO_URL', 'http://localhost:8069')
        self.odoo_db = os.getenv('ODOO_DB', 'odoo')
        self.odoo_username = os.getenv('ODOO_USERNAME', 'admin')
        self.odoo_password = os.getenv('ODOO_PASSWORD', 'admin')
        self.odoo_uid = None

        # Logging
        self.log_file = self.logs_dir / f'odoo_{datetime.now().strftime("%Y%m%d")}.log'

        # Try to authenticate
        self._authenticate()

    def log(self, message: str):
        """Log a message."""
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        log_message = f'[{timestamp}] {message}'
        print(log_message)

        with open(self.log_file, 'a', encoding='utf-8') as f:
            f.write(log_message + '\n')

    def _authenticate(self):
        """Authenticate with Odoo and get UID."""
        try:
            # Common authentication endpoint
            url = f'{self.odoo_url}/web/session/authenticate'
            payload = {
                'jsonrpc': '2.0',
                'method': 'call',
                'params': {
                    'db': self.odoo_db,
                    'login': self.odoo_username,
                    'password': self.odoo_password
                },
                'id': 1
            }

            response = requests.post(url, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()

            if result.get('result', {}).get('uid'):
                self.odoo_uid = result['result']['uid']
                self.log(f'Authenticated with Odoo (UID: {self.odoo_uid})')
            else:
                self.log('Failed to authenticate with Odoo')

        except Exception as e:
            self.log(f'Odoo authentication error: {str(e)}')
            self.log('Odoo will operate in demo/offline mode')

    def _json_rpc_call(self, model: str, method: str, args: Optional[list] = None,
                       kwargs: Optional[dict] = None) -> Optional[Any]:
        """
        Make a JSON-RPC call to Odoo.

        Args:
            model: Odoo model name (e.g., 'account.move')
            method: Model method to call
            args: Positional arguments
            kwargs: Keyword arguments

        Returns:
            Response data or None
        """
        if not self.odoo_uid:
            self.log('Cannot make Odoo call - not authenticated')
            return None

        url = f'{self.odoo_url}/web/dataset/call'
        payload = {
            'jsonrpc': '2.0',
            'method': 'call',
            'params': {
                'model': model,
                'method': method,
                'args': args or [],
                'kwargs': kwargs or {}
            },
            'id': 1
        }

        try:
            response = requests.post(url, json=payload, timeout=30)
            response.raise_for_status()
            result = response.json()

            if 'result' in result:
                return result['result']
            else:
                self.log(f'Odoo call error: {result.get("error", {})}')
                return None

        except Exception as e:
            self.log(f'Odoo call failed: {str(e)}')
            return None

    def create_invoice(self, partner_name: str, amount: float,
                       description: str = 'Invoice', due_days: int = 30) -> Optional[Dict]:
        """
        Create an invoice in Odoo.

        Args:
            partner_name: Customer name
            amount: Invoice amount
            description: Invoice description
            due_days: Days until due

        Returns:
            Invoice data or None
        """
        self.log(f'Creating invoice for {partner_name}: ${amount}')

        # In demo mode, return mock data
        if not self.odoo_uid:
            invoice_data = {
                'demo': True,
                'name': f'DEMO_INV/{datetime.now().strftime("%Y/%m")}',
                'partner': partner_name,
                'amount': amount,
                'date': datetime.now().isoformat(),
                'due_date': (datetime.now() + timedelta(days=due_days)).isoformat()
            }
            self.log(f'Demo invoice created: {invoice_data["name"]}')
            return invoice_data

        # Find or create partner
        partner_id = self._find_or_create_partner(partner_name)
        if not partner_id:
            self.log(f'Could not find/create partner: {partner_name}')
            return None

        # Create invoice
        invoice_vals = {
            'move_type': 'out_invoice',
            'partner_id': partner_id,
            'invoice_date': datetime.now().strftime('%Y-%m-%d'),
            'invoice_date_due': (datetime.now() + timedelta(days=due_days)).strftime('%Y-%m-%d'),
            'narration': description,
            'invoice_line_ids': [(0, 0, {
                'name': description,
                'quantity': 1,
                'price_unit': amount
            })]
        }

        invoice_id = self._json_rpc_call('account.move', 'create', [invoice_vals])

        if invoice_id:
            self.log(f'Invoice created with ID: {invoice_id}')
            return {'id': invoice_id, 'partner': partner_name, 'amount': amount}

        return None

    def record_payment(self, invoice_ref: str, amount: float,
                       payment_date: Optional[str] = None) -> Optional[Dict]:
        """
        Record a payment in Odoo.

        Args:
            invoice_ref: Invoice reference
            amount: Payment amount
            payment_date: Payment date (YYYY-MM-DD)

        Returns:
            Payment data or None
        """
        self.log(f'Recording payment for {invoice_ref}: ${amount}')

        if not self.odoo_uid:
            # Demo mode
            payment_data = {
                'demo': True,
                'invoice_ref': invoice_ref,
                'amount': amount,
                'date': payment_date or datetime.now().isoformat()
            }
            self.log(f'Demo payment recorded')
            return payment_data

        # Find invoice
        invoice_id = self._find_invoice(invoice_ref)
        if not invoice_id:
            self.log(f'Invoice not found: {invoice_ref}')
            return None

        # Register payment
        payment_vals = {
            'invoice_ids': [(4, invoice_id)],
            'amount': amount,
            'payment_date': payment_date or datetime.now().strftime('%Y-%m-%d')
        }

        payment_id = self._json_rpc_call('account.payment', 'create', [payment_vals])

        if payment_id:
            self.log(f'Payment recorded with ID: {payment_id}')
            return {'id': payment_id, 'invoice_ref': invoice_ref, 'amount': amount}

        return None

    def fetch_transactions(self, days: int = 30) -> List[Dict]:
        """
        Fetch accounting transactions from Odoo.

        Args:
            days: Number of days to fetch

        Returns:
            List of transactions
        """
        self.log(f'Fetching transactions for last {days} days')

        if not self.odoo_uid:
            # Demo mode - return mock data
            return [
                {'demo': True, 'date': datetime.now().isoformat(), 'description': 'Demo Transaction', 'amount': 1000}
            ]

        # Fetch account moves
        domain = [
            ('date', '>=', (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d'))
        ]

        moves = self._json_rpc_call('account.move', 'search_read', [domain], {
            'fields': ['name', 'date', 'amount_total', 'partner_id', 'state']
        })

        return moves or []

    def _find_or_create_partner(self, name: str) -> Optional[int]:
        """Find or create a business partner."""
        # Try to find existing partner
        partner_id = self._json_rpc_call('res.partner', 'search', [[('name', '=', name)]])

        if partner_id:
            return partner_id[0]

        # Create new partner
        partner_vals = {'name': name}
        new_id = self._json_rpc_call('res.partner', 'create', [partner_vals])

        return new_id

    def _find_invoice(self, ref: str) -> Optional[int]:
        """Find an invoice by reference."""
        invoice_id = self._json_rpc_call('account.move', 'search', [[('name', '=', ref)]])

        if invoice_id:
            return invoice_id[0]

        return None

    def create_approval_request(self, action: str, details: Dict) -> Path:
        """
        Create an approval request for an Odoo action.

        Args:
            action: Action type (invoice, payment, etc.)
            details: Action details

        Returns:
            Path to approval request file
        """
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f'ODOO_{action.upper()}_{timestamp}.md'
        filepath = self.pending_approval / filename

        content = f'''---
type: odoo_action_request
action: {action}
created: {datetime.now().isoformat()}
status: pending
---

# Odoo Action Approval Request

**Action:** {action.title()}
**Created:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## Details

{json.dumps(details, indent=2)}

## To Approve
Move this file to the `/Approved` folder to execute this action in Odoo.

## To Reject
Move this file to the `/Rejected` folder to discard this action.

---
*Created by OdooIntegration*
'''

        filepath.write_text(content, encoding='utf-8')
        self.log(f'Approval request created: {filepath.name}')

        return filepath


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description='Odoo Integration for AI Employee')
    parser.add_argument('action', choices=['create-invoice', 'record-payment', 'fetch-transactions'],
                       help='Action to perform')
    parser.add_argument('--vault', '-v', type=str, default='.', help='Path to vault')
    parser.add_argument('--partner', '-p', type=str, help='Partner name (for invoice)')
    parser.add_argument('--amount', '-a', type=float, help='Amount')
    parser.add_argument('--invoice', '-i', type=str, help='Invoice reference (for payment)')
    parser.add_argument('--days', '-d', type=int, default=30, help='Days to fetch (for transactions)')

    args = parser.parse_args()

    vault_path = Path(args.vault).resolve()
    if not vault_path.exists():
        print(f'Error: Vault path does not exist: {vault_path}')
        sys.exit(1)

    integration = OdooIntegration(vault_path)

    if args.action == 'create-invoice':
        if not args.partner or not args.amount:
            print('Error: --partner and --amount required for create-invoice')
            sys.exit(1)
        result = integration.create_invoice(args.partner, args.amount)
        print(json.dumps(result, indent=2))

    elif args.action == 'record-payment':
        if not args.invoice or not args.amount:
            print('Error: --invoice and --amount required for record-payment')
            sys.exit(1)
        result = integration.record_payment(args.invoice, args.amount)
        print(json.dumps(result, indent=2))

    elif args.action == 'fetch-transactions':
        transactions = integration.fetch_transactions(args.days)
        print(f'Fetched {len(transactions)} transaction(s):')
        for tx in transactions:
            print(json.dumps(tx, indent=2))


if __name__ == '__main__':
    main()
