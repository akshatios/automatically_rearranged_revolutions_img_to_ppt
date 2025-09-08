import uvicorn
import sys
import os

print("Starting PowerPoint Generator API Server...")
print("Server will be available at: http://localhost:8001")
print("API Documentation: http://localhost:8001/docs")
print("Interactive API: http://localhost:8001/redoc")
print("Health Check: http://localhost:8001/health")
print("\n" + "="*60)
print("To stop the server, press Ctrl+C")
print("="*60 + "\n")

if __name__ == "__main__":
    try:
        uvicorn.run(
            "main:app",
            host="0.0.0.0",
            port=8001,
            reload=False,  # Disable reload for Windows compatibility
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\nServer stopped by user")
        print("Thanks for using PowerPoint Generator API!")
    except Exception as e:
        print(f"\nError starting server: {e}")
        print("Make sure all dependencies are installed: pip install -r requirements.txt")
        sys.exit(1)
