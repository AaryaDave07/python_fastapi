from fastapi import FastAPI, HTTPException, Depends
from sqlalchemy import Column, Integer, String, Float, ForeignKey, create_engine
from sqlalchemy.orm import relationship, sessionmaker, declarative_base, Session

# === Database Setup ===
DATABASE_URL = "sqlite:///./delivery.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# === Models ===
class Rider(Base):
    __tablename__ = "riders"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    phone = Column(String, unique=True, nullable=False)

    orders = relationship("Order", back_populates="rider")


class Shop(Base):
    __tablename__ = "shops"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    address = Column(String, nullable=False)

    items = relationship("Item", back_populates="shop")


class Item(Base):
    __tablename__ = "items"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    price = Column(Float, nullable=False)
    shop_id = Column(Integer, ForeignKey("shops.id"))

    shop = relationship("Shop", back_populates="items")


class Buyer(Base):
    __tablename__ = "buyers"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False)

    orders = relationship("Order", back_populates="buyer")


class Order(Base):
    __tablename__ = "orders"
    id = Column(Integer, primary_key=True, index=True)
    buyer_id = Column(Integer, ForeignKey("buyers.id"))
    item_id = Column(Integer, ForeignKey("items.id"))
    rider_id = Column(Integer, ForeignKey("riders.id"))

    buyer = relationship("Buyer", back_populates="orders")
    item = relationship("Item")
    rider = relationship("Rider", back_populates="orders")
    payment = relationship("Payment", back_populates="order", uselist=False)


class Payment(Base):
    __tablename__ = "payments"
    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("orders.id"))
    amount = Column(Float, nullable=False)
    status = Column(String, default="pending")  # pending, completed

    order = relationship("Order", back_populates="payment")


# === Create Tables ===
Base.metadata.create_all(bind=engine)

# === FastAPI App ===
app = FastAPI(title="Delivery App API")

# === Dependency ===
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# === Helper function to generate CRUD endpoints ===
def crud_routes(model, name: str):
    @app.post(f"/{name}/")
    def create(item: dict, db: Session = Depends(get_db)):
        obj = model(**item)
        db.add(obj)
        db.commit()
        db.refresh(obj)
        return obj

    @app.get(f"/{name}/{{item_id}}")
    def read(item_id: int, db: Session = Depends(get_db)):
        obj = db.query(model).filter(model.id == item_id).first()
        if not obj:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        return obj

    @app.get(f"/{name}/")
    def list_all(db: Session = Depends(get_db)):
        return db.query(model).all()

    @app.put(f"/{name}/{{item_id}}")
    def update(item_id: int, data: dict, db: Session = Depends(get_db)):
        obj = db.query(model).filter(model.id == item_id).first()
        if not obj:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        for key, value in data.items():
            setattr(obj, key, value)
        db.commit()
        db.refresh(obj)
        return obj

    @app.delete(f"/{name}/{{item_id}}")
    def delete(item_id: int, db: Session = Depends(get_db)):
        obj = db.query(model).filter(model.id == item_id).first()
        if not obj:
            raise HTTPException(status_code=404, detail=f"{name} not found")
        db.delete(obj)
        db.commit()
        return {"message": f"{name} deleted"}

# === Register Routes for All Models ===
crud_routes(Rider, "riders")
crud_routes(Shop, "shops")
crud_routes(Item, "items")
crud_routes(Buyer, "buyers")
crud_routes(Order, "orders")
crud_routes(Payment, "payments")
