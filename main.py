from fastapi import FastAPI, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    ForeignKey
)
from sqlalchemy.orm import (
    declarative_base,
    sessionmaker,
    Session
)
from datetime import datetime

DATABASE_URL = "mysql+pymysql://root:123456@localhost:3306/crm_db"

engine = create_engine(DATABASE_URL)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False
)

Base = declarative_base()

app = FastAPI()


class CustomerModel(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True)
    name = Column(String(100))


class MembershipModel(Base):
    __tablename__ = "memberships"

    id = Column(Integer, primary_key=True)
    card_number = Column(String(50), unique=True)
    customer_id = Column(
        Integer,
        ForeignKey("customers.id")
    )


Base.metadata.create_all(bind=engine)


class MembershipRequest(BaseModel):
    card_number: str
    customer_id: int


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def response(
    status_code: int,
    success: bool,
    message: str,
    data=None,
    errors=None
):
    return {
        "status": status_code,
        "success": success,
        "message": message,
        "data": data,
        "errors": errors,
        "timestamp": datetime.now().isoformat()
    }


@app.post(
    "/memberships",
    status_code=status.HTTP_201_CREATED
)
def create_membership(
    request: MembershipRequest,
    db: Session = Depends(get_db)
):

    customer = (
        db.query(CustomerModel)
        .filter(
            CustomerModel.id == request.customer_id
        )
        .first()
    )

    if customer is None:
        raise HTTPException(
            status_code=404,
            detail=response(
                404,
                False,
                "Khách hàng không tồn tại trên hệ thống",
                None,
                ["customer_id không hợp lệ"]
            )
        )

    card = (
        db.query(MembershipModel)
        .filter(
            MembershipModel.card_number == request.card_number
        )
        .first()
    )

    if card is not None:
        raise HTTPException(
            status_code=400,
            detail=response(
                400,
                False,
                "Mã số thẻ thành viên này đã được sử dụng",
                None,
                ["card_number đã tồn tại"]
            )
        )

    membership = MembershipModel(
        card_number=request.card_number,
        customer_id=request.customer_id
    )

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return response(
        201,
        True,
        "Tạo thẻ thành viên thành công",
        {
            "id": membership.id,
            "card_number": membership.card_number,
            "customer_id": membership.customer_id
        },
        None
    )