from main import app
from fastapi.staticfiles import StaticFiles
import uvicorn
import webbrowser
from threading import Timer

app.mount("/", StaticFiles(directory="../frontend/dist", html=True))
if __name__ == "__main__":
    Timer(2, webbrowser.open, args=("http://127.0.0.1:8000",)).start()
    uvicorn.run(app, host="127.0.0.1", port=8000)
