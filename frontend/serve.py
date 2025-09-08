#!/usr/bin/env python3
"""
Simple HTTP server for serving the PowerPoint Generator frontend.
Handles CORS and serves static files.
"""

import os
import sys
import http.server
import socketserver
from urllib.parse import urlparse
import webbrowser

class CORSHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    """HTTP request handler with CORS support"""
    
    def end_headers(self):
        # Add CORS headers
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        super().end_headers()
    
    def do_OPTIONS(self):
        """Handle preflight OPTIONS requests"""
        self.send_response(200, "OK")
        self.end_headers()
    
    def log_message(self, format, *args):
        """Custom log format"""
        print(f"WEB {format % args}")

def start_server(port=3000, directory=None):
    """Start the HTTP server"""
    if directory:
        os.chdir(directory)
    
    handler = CORSHTTPRequestHandler
    
    try:
        with socketserver.TCPServer(("", port), handler) as httpd:
            server_url = f"http://localhost:{port}"
            
            print("PowerPoint Generator Frontend Server")
            print("=" * 50)
            print(f"Server URL: {server_url}")
            print(f"Serving: {os.getcwd()}")
            print(f"Port: {port}")
            print("=" * 50)
            print("Press Ctrl+C to stop the server")
            print()
            
            # Try to open browser
            try:
                print("Opening browser...")
                webbrowser.open(server_url)
            except Exception as e:
                print(f"Could not open browser: {e}")
                print(f"Please manually open: {server_url}")
            
            print(f"Server is running on {server_url}")
            print()
            
            httpd.serve_forever()
            
    except KeyboardInterrupt:
        print("\n\nServer stopped by user")
        print("Thanks for using PowerPoint Generator!")
    except OSError as e:
        if e.errno == 98:  # Address already in use
            print(f"Port {port} is already in use")
            print(f"Try a different port: python serve.py {port + 1}")
        else:
            print(f"Server error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    # Parse command line arguments
    port = 3000
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("Invalid port number")
            sys.exit(1)
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    start_server(port, script_dir)
