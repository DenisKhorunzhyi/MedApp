from sqlalchemy import select, func


def test_demo_seed_contains_six_labs_vitals_and_alerts(client):
    from app.seed import seed_database
    from app.db.session import SessionLocal
    from app.models import User, LabTest, VitalMeasurement, Alert
    seed_database()
    db=SessionLocal()
    try:
        user=db.scalar(select(User).where(User.email=='patient@medscope.example.com'))
        assert user is not None
        labs=db.scalar(select(func.count()).select_from(LabTest).where(LabTest.user_id==user.id)) or 0
        vitals=db.scalar(select(func.count()).select_from(VitalMeasurement).where(VitalMeasurement.user_id==user.id)) or 0
        alerts=db.scalar(select(func.count()).select_from(Alert).where(Alert.user_id==user.id)) or 0
        assert labs >= 6
        assert vitals >= 8
        assert alerts >= 3
    finally:
        db.close()



def test_demo_seed_tops_up_existing_patient_data_without_duplicates(client):
    from sqlalchemy import select, func
    from app.seed import seed_database
    from app.db.session import SessionLocal
    from app.models import User, LabTest, VitalMeasurement

    # First seed creates a normal v3 demo. Remove part of it to mimic an existing/partial v2 volume.
    seed_database()
    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == 'patient@medscope.example.com'))
        labs = list(db.scalars(select(LabTest).where(
            LabTest.user_id == user.id,
            LabTest.title.like('Демонстраційний профіль%'),
        ).order_by(LabTest.collected_at)))
        vitals = list(db.scalars(select(VitalMeasurement).where(
            VitalMeasurement.user_id == user.id,
            VitalMeasurement.notes == 'Синтетичні демонстраційні дані',
        ).order_by(VitalMeasurement.measured_at)))
        for row in labs[1:]:
            db.delete(row)
        for row in vitals[2:]:
            db.delete(row)
        db.commit()
    finally:
        db.close()

    seed_database()
    seed_database()  # idempotency: repeated startup must not duplicate demo rows

    db = SessionLocal()
    try:
        user = db.scalar(select(User).where(User.email == 'patient@medscope.example.com'))
        demo_labs = db.scalar(select(func.count()).select_from(LabTest).where(
            LabTest.user_id == user.id,
            LabTest.title.like('Демонстраційний профіль%'),
        )) or 0
        demo_vitals = db.scalar(select(func.count()).select_from(VitalMeasurement).where(
            VitalMeasurement.user_id == user.id,
            VitalMeasurement.notes == 'Синтетичні демонстраційні дані',
        )) or 0
        assert demo_labs == 6
        assert demo_vitals == 10
    finally:
        db.close()
