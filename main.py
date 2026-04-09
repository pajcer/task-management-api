from fastapi import FastAPI, Depends, HTTPException
from sqlalchemy.orm import Session
from database import SessionLocal, engine, Base
import models, schemas, auth
from jose import jwt, JWTError

app = FastAPI()

Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user(token: str, db: Session):
    try:
        payload = jwt.decode(token, auth.SECRET_KEY, algorithms=[auth.ALGORITHM])
        user_id = payload.get("user_id")
        return db.query(models.User).filter(models.User.id == user_id).first()
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid email or password")


# 🧑 REGISTER
@app.post("/register")
def register(user: schemas.UserCreate, db: Session = Depends(get_db)):
    hashed = auth.hash_password(user.password)

    new_user = models.User(
        name=user.name,
        email=user.email,
        password=hashed
    )

    db.add(new_user)
    db.commit()
    return {"message": "User created successfully"}


# 🔑 LOGIN
@app.post("/login")
def login(user: schemas.UserLogin, db: Session = Depends(get_db)):
    db_user = db.query(models.User).filter(models.User.email == user.email).first()

    if not db_user or not auth.verify_password(user.password, db_user.password):
        raise HTTPException(status_code=400, detail="Invalid credentials")

    token = auth.create_token({"user_id": db_user.id})

    return {"access_token": token}


# ➕ CREATE TASK
@app.post("/tasks")
def create_task(task: schemas.TaskCreate, token: str, db: Session = Depends(get_db)):
    user = get_current_user(token, db)

    new_task = models.Task(
        title=task.title,
        description=task.description,
        owner_id=user.id
    )

    db.add(new_task)
    db.commit()
    return {"message": "Task created successfully"}


# 📄 GET TASKS
@app.get("/tasks")
def get_tasks(token: str, db: Session = Depends(get_db)):
    user = get_current_user(token, db)
    return db.query(models.Task).filter(models.Task.owner_id == user.id).all()


# ✏️ UPDATE TASK
@app.put("/tasks/{task_id}")
def update_task(task_id: int, task: schemas.TaskCreate, token: str, db: Session = Depends(get_db)):
    user = get_current_user(token, db)

    db_task = db.query(models.Task).filter(models.Task.id == task_id, models.Task.owner_id == user.id).first()

    if not db_task:
        raise HTTPException(status_code=404)

    db_task.title = task.title
    db_task.description = task.description

    db.commit()
    return {"message": "Task updated successfully"}


# ❌ DELETE TASK
@app.delete("/tasks/{task_id}")
def delete_task(task_id: int, token: str, db: Session = Depends(get_db)):
    user = get_current_user(token, db)

    db_task = db.query(models.Task).filter(models.Task.id == task_id, models.Task.owner_id == user.id).first()

    if not db_task:
        raise HTTPException(status_code=404)

    db.delete(db_task)
    db.commit()

    return {"message": "Task deleted successfully"}