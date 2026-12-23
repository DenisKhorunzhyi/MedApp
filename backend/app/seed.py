from sqlalchemy import select, func
from app.db.session import SessionLocal
from app.models import User, PatientProfile, LabIndicatorDefinition, VitalMeasurement, LabTest, LabResult
from app.core.security import hash_password
from app.services.alerts import create_alerts_for_lab_test
from datetime import datetime, timedelta

# The reference values below are demonstrational defaults for the bachelor project.
# Imported reports keep their own reference intervals and override these values.
DEFAULT_INDICATORS = [
    # CBC / hematology
    ('HGB', 'Гемоглобін', 'Загальний аналіз крові', 'г/л', 130, 170, ['гемоглобин', 'hemoglobin', 'hb']),
    ('RBC', 'Еритроцити', 'Загальний аналіз крові', 'Т/л', 4.0, 5.5, ['эритроциты', 'red blood cells', 'rbc']),
    ('HCT', 'Гематокрит', 'Загальний аналіз крові', '%', 40, 50, ['hematocrit', 'гематокрит']),
    ('WBC', 'Лейкоцити', 'Загальний аналіз крові', 'Г/л', 4.0, 9.0, ['лейкоциты', 'white blood cells', 'wbc']),
    ('PLT', 'Тромбоцити', 'Загальний аналіз крові', 'Г/л', 150, 400, ['тромбоциты', 'platelets', 'plt']),
    ('PCT', 'Тромбокрит', 'Загальний аналіз крові', '%', None, None, ['тромбокрит', 'plateletcrit']),
    ('IG_ABS', 'Незрілі гранулоцити', 'Загальний аналіз крові', 'Г/л', None, None, ['незрілі гранулоцити', 'незрелые гранулоциты', 'immature granulocytes']),
    ('IG_PCT', 'Незрілі гранулоцити', 'Загальний аналіз крові', '%', None, None, ['незрілі гранулоцити', 'незрелые гранулоциты', 'immature granulocytes']),
    ('MCV', 'Середній об’єм еритроцитів', 'Загальний аналіз крові', 'fL', None, None, ["середній об'єм еритроцитів", 'середній об`єм еритроцитів', 'средний объем эритроцитов', 'mcv']),
    ('MCH', 'Середній вміст гемоглобіну в одному еритроциті', 'Загальний аналіз крові', 'пг', None, None, ['середній вміст гемоглобіну в одному еритроциті', 'среднее содержание гемоглобина в эритроците', 'mch']),
    ('MCHC', 'Середня концентрація гемоглобіну в еритроцитах', 'Загальний аналіз крові', 'Г/л', None, None, ['середня концентрація гемоглобіну в еритроцитах', 'средняя концентрация гемоглобина в эритроцитах', 'mchc']),
    ('RDW', 'Ширина розподілення еритроцитів по об’єму', 'Загальний аналіз крові', '%', None, None, ["ширина розподілення еритроцитів по об'єму", 'ширина розподілення еритроцитів по об`єму', 'rdw', 'rdw-cv']),
    ('MPV', 'Середній об’єм тромбоцитів', 'Загальний аналіз крові', 'fL', None, None, ["середній об'єм тромбоцитів", 'середній об`єм тромбоцитів', 'средний объем тромбоцитов', 'mpv']),
    ('PDW', 'Ширина розподілення тромбоцитів по об’єму', 'Загальний аналіз крові', '%', None, None, ["ширина розподілення тромбоцитів по об'єму", 'ширина розподілення тромбоцитів по об`єму', 'pdw']),
    ('NEUT', 'Загальні нейтрофіли', 'Загальний аналіз крові', '%', 45, 70, ['нейтрофилы', 'нейтрофіли', 'загальні нейтрофіли', 'neutrophils', 'neut']),
    ('NEUT_ABS', 'Загальні нейтрофіли', 'Загальний аналіз крові', 'Г/л', None, None, ['нейтрофилы', 'нейтрофіли', 'загальні нейтрофіли', 'neutrophils']),
    ('LYM', 'Лімфоцити', 'Загальний аналіз крові', '%', 20, 40, ['лимфоциты', 'lymphocytes', 'lym']),
    ('LYM_ABS', 'Лімфоцити', 'Загальний аналіз крові', 'Г/л', None, None, ['лимфоциты', 'lymphocytes']),
    ('MONO', 'Моноцити', 'Загальний аналіз крові', '%', 3, 11, ['моноциты', 'monocytes', 'mono']),
    ('MONO_ABS', 'Моноцити', 'Загальний аналіз крові', 'Г/л', None, None, ['моноциты', 'monocytes']),
    ('EOS', 'Еозинофіли', 'Загальний аналіз крові', '%', None, None, ['эозинофилы', 'eosinophils', 'eos']),
    ('EOS_ABS', 'Еозинофіли', 'Загальний аналіз крові', 'Г/л', None, None, ['эозинофилы', 'eosinophils']),
    ('BASO', 'Базофіли', 'Загальний аналіз крові', '%', None, None, ['базофилы', 'basophils', 'baso']),
    ('BASO_ABS', 'Базофіли', 'Загальний аналіз крові', 'Г/л', None, None, ['базофилы', 'basophils']),
    ('META_PCT', 'Метамієлоцити', 'Загальний аналіз крові', '%', None, None, ['метамиелоциты', 'metamyelocytes']),
    ('META_ABS', 'Метамієлоцити', 'Загальний аналіз крові', 'Г/л', None, None, ['метамиелоциты', 'metamyelocytes']),
    ('MYELO_PCT', 'Мієлоцити', 'Загальний аналіз крові', '%', None, None, ['миелоциты', 'myelocytes']),
    ('MYELO_ABS', 'Мієлоцити', 'Загальний аналіз крові', 'Г/л', None, None, ['миелоциты', 'myelocytes']),
    ('VIRO_PCT', 'Віроцити', 'Загальний аналіз крові', '%', None, None, ['вироциты', 'атипові мононуклеари', 'atypical lymphocytes']),
    ('VIRO_ABS', 'Віроцити', 'Загальний аналіз крові', 'Г/л', None, None, ['вироциты', 'атипові мононуклеари']),
    ('ESR', 'Швидкість осідання еритроцитів', 'Загальний аналіз крові', 'мм/год', 2, 15, ['шое', 'сое', 'esr', 'швидкість осідання еритроцитів']),

    # Biochemistry / liver / kidney / glucose
    ('GLU', 'Глюкоза', 'Вуглеводний обмін', 'ммоль/л', 3.9, 5.6, ['глюкоза крови', 'glucose', 'glu']),
    ('HBA1C', 'Глікований гемоглобін', 'Вуглеводний обмін', '%', None, None, ['гликированный гемоглобин', 'hba1c', 'glycated hemoglobin']),
    ('INS', 'Інсулін', 'Вуглеводний обмін', 'мкОд/мл', None, None, ['инсулин', 'insulin']),
    ('ALT', 'АЛТ', 'Печінкові показники', 'Од/л', 0, 41, ['alt', 'аланінамінотрансфераза', 'аланинаминотрансфераза']),
    ('AST', 'АСТ', 'Печінкові показники', 'Од/л', 0, 40, ['ast', 'аспартатамінотрансфераза', 'аспартатаминотрансфераза']),
    ('GGT', 'Гамма-глутамілтрансфераза', 'Печінкові показники', 'Од/л', None, None, ['ггт', 'ггтп', 'ggt', 'gamma glutamyl transferase']),
    ('ALP', 'Лужна фосфатаза', 'Печінкові показники', 'Од/л', None, None, ['щелочная фосфатаза', 'alp', 'alkaline phosphatase']),
    ('BILI', 'Білірубін загальний', 'Печінкові показники', 'мкмоль/л', 5, 21, ['билирубин общий', 'total bilirubin', 'bilirubin']),
    ('BILI_DIR', 'Білірубін прямий', 'Печінкові показники', 'мкмоль/л', None, None, ['билирубин прямой', 'direct bilirubin']),
    ('BILI_IND', 'Білірубін непрямий', 'Печінкові показники', 'мкмоль/л', None, None, ['билирубин непрямой', 'indirect bilirubin']),
    ('TP', 'Загальний білок', 'Біохімія', 'г/л', 64, 83, ['общий белок', 'total protein']),
    ('ALB', 'Альбумін', 'Біохімія', 'г/л', None, None, ['альбумин', 'albumin']),
    ('CREA', 'Креатинін', 'Ниркові показники', 'мкмоль/л', 62, 106, ['креатинин', 'creatinine']),
    ('UREA', 'Сечовина', 'Ниркові показники', 'ммоль/л', 2.8, 8.3, ['мочевина', 'urea']),
    ('URIC', 'Сечова кислота', 'Ниркові показники', 'мкмоль/л', None, None, ['мочевая кислота', 'uric acid']),
    ('EGFR', 'Розрахункова ШКФ', 'Ниркові показники', 'мл/хв/1.73м²', None, None, ['шкф', 'egfr', 'gfr']),
    ('AMYL', 'Амілаза', 'Біохімія', 'Од/л', None, None, ['амилаза', 'amylase']),
    ('LIPASE', 'Ліпаза', 'Біохімія', 'Од/л', None, None, ['липаза', 'lipase']),
    ('LDH', 'Лактатдегідрогеназа', 'Біохімія', 'Од/л', None, None, ['лдг', 'ldh', 'lactate dehydrogenase']),

    # Lipids
    ('CHOL', 'Холестерин загальний', 'Ліпідний профіль', 'ммоль/л', 3.0, 5.2, ['загальний холестерин', 'холестерин общий', 'cholesterol', 'total cholesterol']),
    ('LDL', 'ЛПНЩ', 'Ліпідний профіль', 'ммоль/л', None, None, ['лпнп', 'лпнщ', 'ldl', 'low density lipoprotein']),
    ('HDL', 'ЛПВЩ', 'Ліпідний профіль', 'ммоль/л', None, None, ['лпвп', 'лпвщ', 'hdl', 'high density lipoprotein']),
    ('TG', 'Тригліцериди', 'Ліпідний профіль', 'ммоль/л', None, None, ['триглицериды', 'triglycerides', 'tg']),
    ('VLDL', 'ЛПДНЩ', 'Ліпідний профіль', 'ммоль/л', None, None, ['лпднп', 'vldl']),

    # Inflammation / iron / vitamins / minerals
    ('CRP', 'C-реактивний білок', 'Запальні маркери', 'мг/л', 0, 5, ['с-реактивный белок', 'c reactive protein', 'crp']),
    ('RF', 'Ревматоїдний фактор', 'Запальні маркери', 'МО/мл', None, None, ['ревматоидный фактор', 'rheumatoid factor', 'rf']),
    ('FERR', 'Феритин', 'Обмін заліза', 'нг/мл', None, None, ['ферритин', 'ferritin']),
    ('IRON', 'Залізо', 'Обмін заліза', 'мкмоль/л', None, None, ['железо', 'serum iron', 'iron']),
    ('TRANSF', 'Трансферин', 'Обмін заліза', 'г/л', None, None, ['трансферрин', 'transferrin']),
    ('B12', 'Вітамін B12', 'Вітаміни та мікроелементи', 'пг/мл', None, None, ['витамин b12', 'vitamin b12', 'кобаламін']),
    ('FOLATE', 'Фолієва кислота', 'Вітаміни та мікроелементи', 'нг/мл', None, None, ['фолиевая кислота', 'folate', 'folic acid']),
    ('VITD', 'Вітамін D (25-OH)', 'Вітаміни та мікроелементи', 'нг/мл', None, None, ['витамин d', '25-oh vitamin d', '25(oh)d']),
    ('CA', 'Кальцій', 'Вітаміни та мікроелементи', 'ммоль/л', None, None, ['кальций', 'calcium']),
    ('MG', 'Магній', 'Вітаміни та мікроелементи', 'ммоль/л', None, None, ['магний', 'magnesium']),
    ('PHOS', 'Фосфор', 'Вітаміни та мікроелементи', 'ммоль/л', None, None, ['фосфор', 'phosphorus']),
    ('NA', 'Натрій', 'Електроліти', 'ммоль/л', None, None, ['натрий', 'sodium']),
    ('K', 'Калій', 'Електроліти', 'ммоль/л', None, None, ['калий', 'potassium']),
    ('CL', 'Хлор', 'Електроліти', 'ммоль/л', None, None, ['хлориды', 'chloride']),

    # Thyroid / hormones
    ('TSH', 'ТТГ', 'Щитоподібна залоза', 'мМО/л', 0.4, 4.0, ['tsh', 'тиреотропний гормон', 'тиреотропный гормон']),
    ('FT4', 'Т4 вільний', 'Щитоподібна залоза', 'пмоль/л', None, None, ['т4 свободный', 'вільний т4', 'free t4', 'ft4']),
    ('FT3', 'Т3 вільний', 'Щитоподібна залоза', 'пмоль/л', None, None, ['т3 свободный', 'вільний т3', 'free t3', 'ft3']),
    ('AT_TPO', 'Антитіла до ТПО', 'Щитоподібна залоза', 'МО/мл', None, None, ['ат-тпо', 'anti-tpo', 'антитела к тпо']),
    ('PROL', 'Пролактин', 'Гормони', 'нг/мл', None, None, ['пролактин', 'prolactin']),
    ('TESTO', 'Тестостерон', 'Гормони', 'нмоль/л', None, None, ['тестостерон', 'testosterone']),
    ('CORT', 'Кортизол', 'Гормони', 'нмоль/л', None, None, ['кортизол', 'cortisol']),
    ('ESTR', 'Естрадіол', 'Гормони', 'пг/мл', None, None, ['эстрадиол', 'estradiol']),
    ('PROG', 'Прогестерон', 'Гормони', 'нг/мл', None, None, ['прогестерон', 'progesterone']),

    # Coagulation
    ('INR', 'МНВ', 'Коагулограма', '', None, None, ['мно', 'inr']),
    ('PT', 'Протромбіновий час', 'Коагулограма', 'с', None, None, ['протромбиновое время', 'prothrombin time', 'pt']),
    ('APTT', 'АЧТЧ', 'Коагулограма', 'с', None, None, ['ачтв', 'аптч', 'aptt']),
    ('FIBR', 'Фібриноген', 'Коагулограма', 'г/л', None, None, ['фибриноген', 'fibrinogen']),
    ('DDIMER', 'D-димер', 'Коагулограма', 'нг/мл', None, None, ['д-димер', 'd-dimer', 'd dimer']),

    # Urinalysis (numeric / semi-quantitative values where numeric parsing applies)
    ('UR_PH', 'pH сечі', 'Загальний аналіз сечі', '', None, None, ['ph сечі', 'ph мочи', 'urine ph']),
    ('UR_SG', 'Питома вага сечі', 'Загальний аналіз сечі', '', None, None, ['удельный вес мочи', 'specific gravity', 'sg']),
    ('UR_PROT', 'Білок у сечі', 'Загальний аналіз сечі', 'г/л', None, None, ['белок в моче', 'urine protein']),
    ('UR_GLU', 'Глюкоза у сечі', 'Загальний аналіз сечі', 'ммоль/л', None, None, ['глюкоза в моче', 'urine glucose']),
    ('UR_WBC', 'Лейкоцити у сечі', 'Загальний аналіз сечі', 'в п/з', None, None, ['лейкоциты в моче', 'urine leukocytes']),
    ('UR_RBC', 'Еритроцити у сечі', 'Загальний аналіз сечі', 'в п/з', None, None, ['эритроциты в моче', 'urine erythrocytes']),
]



def seed_database():
    db = SessionLocal()
    try:
        for code, name, cat, unit, lo, hi, aliases in DEFAULT_INDICATORS:
            row = db.scalar(select(LabIndicatorDefinition).where(LabIndicatorDefinition.code == code))
            if not row:
                db.add(LabIndicatorDefinition(code=code, name=name, category=cat, unit=unit, ref_min=lo, ref_max=hi, aliases=aliases, active=True))
            else:
                # Update aliases without overwriting administrator-edited ranges.
                if not row.aliases:
                    row.aliases = aliases
        users = [
            ('admin@medscope.example.com', 'Admin123!', 'ADMIN', 'System', 'Admin'),
            ('patient@medscope.example.com', 'Patient123!', 'PATIENT', 'Demo', 'Patient'),
        ]
        for email, pw, role, fn, ln in users:
            if not db.scalar(select(User).where(User.email == email)):
                u = User(email=email, password_hash=hash_password(pw), role=role, is_active=True)
                db.add(u)
                db.flush()
                db.add(PatientProfile(user_id=u.id, first_name=fn, last_name=ln))
        db.flush()
        demo = db.scalar(select(User).where(User.email == 'patient@medscope.example.com'))
        if demo:
            base = datetime(2026, 1, 10, 8, 0, 0)
            samples = [
                (0, 76.1, 132, 84, 76, 97, 36.6),
                (20, 75.6, 130, 82, 74, 97, 36.5),
                (45, 75.0, 129, 82, 72, 98, 36.6),
                (75, 74.7, 128, 81, 71, 98, 36.5),
                (105, 74.3, 126, 80, 70, 98, 36.5),
                (140, 73.9, 125, 80, 69, 98, 36.4),
                (175, 73.5, 124, 79, 68, 98, 36.6),
                (205, 73.2, 123, 79, 68, 99, 36.5),
                (230, 72.9, 122, 78, 67, 98, 36.5),
                (249, 72.6, 121, 78, 67, 98, 36.6),
            ]
            for day, w, sys, dia, pulse, spo2, temp in samples:
                measured_at = base + timedelta(days=day)
                exists = db.scalar(select(VitalMeasurement.id).where(
                    VitalMeasurement.user_id == demo.id,
                    VitalMeasurement.measured_at == measured_at,
                    VitalMeasurement.notes == 'Синтетичні демонстраційні дані',
                ))
                if not exists:
                    db.add(VitalMeasurement(user_id=demo.id, measured_at=measured_at, weight_kg=w, systolic=sys, diastolic=dia, pulse=pulse, spo2=spo2, temperature=temp, notes='Синтетичні демонстраційні дані'))

            defs = {code: db.scalar(select(LabIndicatorDefinition).where(LabIndicatorDefinition.code == code)) for code in ['HGB','WBC','GLU','CHOL','CRP','ALT','CREA','TSH','FERR','VITD']}
            panels = [
                ('Демонстраційний профіль — січень', datetime(2026,1,10,9,0), {'HGB':151,'WBC':6.1,'GLU':4.8,'CHOL':4.4,'CRP':1.6,'ALT':24,'CREA':84}),
                ('Демонстраційний профіль — березень', datetime(2026,3,15,9,0), {'HGB':146,'WBC':6.4,'GLU':4.9,'CHOL':4.6,'CRP':1.9,'ALT':25,'CREA':86}),
                ('Демонстраційний профіль — травень', datetime(2026,5,20,9,0), {'HGB':141,'WBC':7.2,'GLU':5.0,'CHOL':4.8,'CRP':2.1,'ALT':27,'CREA':88,'FERR':42}),
                ('Демонстраційний профіль — липень', datetime(2026,7,18,9,0), {'HGB':136,'WBC':8.0,'GLU':5.1,'CHOL':5.1,'CRP':2.7,'ALT':29,'CREA':90,'TSH':2.1}),
                ('Демонстраційний профіль — серпень', datetime(2026,8,14,9,0), {'HGB':132,'WBC':9.7,'GLU':5.2,'CHOL':5.4,'CRP':3.5,'ALT':31,'CREA':92,'VITD':27}),
                ('Демонстраційний профіль — вересень', datetime(2026,9,16,9,0), {'HGB':128,'WBC':10.8,'GLU':5.3,'CHOL':5.8,'CRP':4.2,'ALT':33,'CREA':93,'FERR':31,'VITD':24}),
            ]
            for title, collected_at, values in panels:
                exists = db.scalar(select(LabTest.id).where(LabTest.user_id == demo.id, LabTest.title == title))
                if exists:
                    continue
                test = LabTest(user_id=demo.id, title=title, lab_name='MedScope Demo Lab', collected_at=collected_at)
                db.add(test); db.flush()
                for code, value in values.items():
                    ind=defs.get(code)
                    if ind:
                        db.add(LabResult(lab_test_id=test.id, indicator_id=ind.id, value=value, note='Синтетичні демонстраційні дані'))
                db.flush()
                test=db.scalar(select(LabTest).where(LabTest.id==test.id))
                create_alerts_for_lab_test(db,test)
        db.commit()
    finally:
        db.close()


if __name__ == '__main__':
    seed_database()
