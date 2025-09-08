#!/usr/bin/env python3
"""
Complete launcher for PowerPoint Generator Application
Starts both backend API and frontend server
"""

import os
import sys
import time
import signal
import subprocess
import threading
import webbrowser
from pathlib import Path

class AppLauncher:
    def __init__(self):
        self.backend_process = None
        self.frontend_process = None
        self.running = True
        
    def start_backend(self):
        """Start the FastAPI backend server"""
        try:
            print("Starting FastAPI Backend Server...")
            self.backend_process = subprocess.Popen(
                [sys.executable, "start_server.py"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait a bit for backend to start
            time.sleep(3)
            
            if self.backend_process.poll() is None:
                print("Backend server started successfully on port 8001")
                return True
            else:
                stdout, stderr = self.backend_process.communicate()
                print(f"Backend failed to start:")
                print(f"   stdout: {stdout}")
                print(f"   stderr: {stderr}")
                return False
                
        except Exception as e:
            print(f"Error starting backend: {e}")
            return False
    
    def start_frontend(self):
        """Start the frontend HTTP server"""
        try:
            print("Starting Frontend Server...")
            frontend_path = Path("frontend")
            
            self.frontend_process = subprocess.Popen(
                [sys.executable, "serve.py", "3000"],
                cwd=frontend_path,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait a bit for frontend to start
            time.sleep(2)
            
            if self.frontend_process.poll() is None:
                print("Frontend server started successfully on port 3000")
                return True
            else:
                stdout, stderr = self.frontend_process.communicate()
                print(f"Frontend failed to start:")
                print(f"   stdout: {stdout}")
                print(f"   stderr: {stderr}")
                return False
                
        except Exception as e:
            print(f"Error starting frontend: {e}")
            return False
    
    def check_dependencies(self):
        """Check if all required files exist"""
        required_files = [
            "main.py",
            "start_server.py", 
            "image_processor.py",
            "ppt_templates.py",
            "frontend/index.html",
            "frontend/styles.css",
            "frontend/script.js",
            "frontend/serve.py"
        ]
        
        missing_files = []
        for file in required_files:
            if not os.path.exists(file):
                missing_files.append(file)
        
        if missing_files:
            print("Missing required files:")
            for file in missing_files:
                print(f"   - {file}")
            return False
        
        print("All required files found")
        return True
    
    def open_browser(self):
        """Open the application in browser"""
        try:
            time.sleep(1)  # Give servers time to fully start
            print("Opening PowerPoint Generator in browser...")
            webbrowser.open("http://localhost:3000")
            print("Browser opened")
        except Exception as e:
            print(f"Could not open browser: {e}")
            print("Please manually open: http://localhost:3000")
    
    def monitor_processes(self):
        """Monitor backend and frontend processes"""
        while self.running:
            try:
                # Check backend
                if self.backend_process and self.backend_process.poll() is not None:
                    print("Backend process has stopped")
                    break
                
                # Check frontend  
                if self.frontend_process and self.frontend_process.poll() is not None:
                    print("Frontend process has stopped")
                    break
                
                time.sleep(1)
                
            except KeyboardInterrupt:
                break
    
    def stop_servers(self):
        """Stop both servers"""
        print("\nStopping servers...")
        self.running = False
        
        if self.backend_process:
            try:
                self.backend_process.terminate()
                self.backend_process.wait(timeout=5)
                print("Backend server stopped")
            except subprocess.TimeoutExpired:
                self.backend_process.kill()
                print("Backend server force-killed")
            except Exception as e:
                print(f"Error stopping backend: {e}")
        
        if self.frontend_process:
            try:
                self.frontend_process.terminate()
                self.frontend_process.wait(timeout=5)
                print("Frontend server stopped")
            except subprocess.TimeoutExpired:
                self.frontend_process.kill()
                print("Frontend server force-killed")
            except Exception as e:
                print(f"Error stopping frontend: {e}")
    
    def signal_handler(self, signum, frame):
        """Handle Ctrl+C"""
        print(f"\nReceived signal {signum}")
        self.stop_servers()
        sys.exit(0)
    
    def launch(self):
        """Main launch function"""
        print("PowerPoint Generator Application Launcher")
        print("=" * 60)
        
        # Setup signal handler
        signal.signal(signal.SIGINT, self.signal_handler)
        signal.signal(signal.SIGTERM, self.signal_handler)
        
        # Check dependencies
        if not self.check_dependencies():
            print("Cannot start application due to missing files")
            return False
        
        try:
            # Start backend
            if not self.start_backend():
                print("Failed to start backend server")
                return False
            
            # Start frontend
            if not self.start_frontend():
                print("Failed to start frontend server")
                self.stop_servers()
                return False
            
            # Open browser
            browser_thread = threading.Thread(target=self.open_browser)
            browser_thread.daemon = True
            browser_thread.start()
            
            # Show success message
            print("\n" + "=" * 60)
            print("PowerPoint Generator is now running!")
            print("=" * 60)
            print("Frontend: http://localhost:3000")
            print("Backend API: http://localhost:8001")
            print("API Docs: http://localhost:8001/docs")
            print("Health: http://localhost:8001/health")
            print("=" * 60)
            print("Press Ctrl+C to stop both servers")
            print("=" * 60)
            print()
            
            # Monitor processes
            self.monitor_processes()
            
            return True
            
        except KeyboardInterrupt:
            print("\nApplication interrupted by user")
        except Exception as e:
            print(f"\nUnexpected error: {e}")
        finally:
            self.stop_servers()
        
        return False

def main():
    """Main function"""
    launcher = AppLauncher()
    
    try:
        success = launcher.launch()
        if success:
            print("PowerPoint Generator shut down successfully")
        else:
            print("PowerPoint Generator encountered errors")
            sys.exit(1)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
