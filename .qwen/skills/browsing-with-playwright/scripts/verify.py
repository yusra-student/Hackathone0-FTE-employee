#!/usr/bin/env python3
"""Verify Playwright MCP server is running and accessible."""
import subprocess
import sys
import platform

def check_process_windows():
    """Check if Playwright MCP is running on Windows."""
    try:
        result = subprocess.run(
            ["tasklist", "/FI", "WINDOWTITLE eq *playwright*"],
            capture_output=True, text=True
        )
        return "@playwright/mcp" in result.stdout or "node" in result.stdout
    except Exception:
        return False

def check_process_unix():
    """Check if Playwright MCP is running on Unix-like systems."""
    try:
        result = subprocess.run(
            ["pgrep", "-f", "@playwright/mcp"],
            capture_output=True, text=True
        )
        return result.returncode == 0
    except Exception:
        return False

def check_server_http(port=8808):
    """Check if server is responding on HTTP."""
    try:
        import urllib.request
        url = f"http://localhost:{port}"
        req = urllib.request.Request(url, method='GET')
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status == 200
    except Exception:
        return False

def main():
    system = platform.system()
    
    # Check process
    if system == "Windows":
        process_running = check_process_windows()
    else:
        process_running = check_process_unix()
    
    # Check HTTP
    http_responding = check_server_http()
    
    if process_running and http_responding:
        print("✓ Playwright MCP server running and responding")
        sys.exit(0)
    elif process_running:
        print("⚠ Playwright MCP process found but not responding on HTTP")
        print("  Server may be starting up...")
        sys.exit(1)
    else:
        if system == "Windows":
            print("✗ Server not running. Run: scripts\\start-server.bat")
        else:
            print("✗ Server not running. Run: bash scripts/start-server.sh")
        sys.exit(1)

if __name__ == "__main__":
    main()
