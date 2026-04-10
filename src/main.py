import uvicorn
from src.config import settings

if __name__ == "__main__":
    settings.load_all(parse_args=(settings.MODE == "cmd"))
    if settings.MODE == "cmd":
        from src.start import run_cmd_logic
        run_cmd_logic()
    else:
        print(f"Starting service on port {settings.APP_PORT}")
        uvicorn.run(
            "src.start:app",
            host="0.0.0.0",
            port=settings.APP_PORT,
            reload=True
        )
