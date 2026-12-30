from fastapi import FastAPI

app = FastAPI(title="AI Requirement Clarifier")


@app.get("/")
def home():
    return {
        "message": "AI Requirement Clarifier Backend is running!"
    }