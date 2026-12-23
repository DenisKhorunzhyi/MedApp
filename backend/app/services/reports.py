from __future__ import annotations

from io import BytesIO
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Iterable

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    User, PatientProfile, VitalMeasurement, LabTest, LabResult,
    LabIndicatorDefinition, Alert, Document,
)
from app.services.alerts import range_status


def _fmt(v):
    if v is None:
        return '—'
    if isinstance(v, float):
        return f'{v:g}'
    return str(v)


def _pdf_styles():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib import colors

    font_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
    bold_path = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
    if Path(font_path).exists() and 'MedScopeSans' not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont('MedScopeSans', font_path))
        pdfmetrics.registerFont(TTFont('MedScopeSans-Bold', bold_path if Path(bold_path).exists() else font_path))
    base = 'MedScopeSans' if 'MedScopeSans' in pdfmetrics.getRegisteredFontNames() else 'Helvetica'
    bold = 'MedScopeSans-Bold' if 'MedScopeSans-Bold' in pdfmetrics.getRegisteredFontNames() else 'Helvetica-Bold'
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='MS_Title', fontName=bold, fontSize=20, leading=25, textColor=colors.HexColor('#123047'), spaceAfter=14))
    styles.add(ParagraphStyle(name='MS_H2', fontName=bold, fontSize=13, leading=17, textColor=colors.HexColor('#123047'), spaceBefore=10, spaceAfter=8))
    styles.add(ParagraphStyle(name='MS_Body', fontName=base, fontSize=9.5, leading=14, textColor=colors.HexColor('#334155')))
    styles.add(ParagraphStyle(name='MS_Small', fontName=base, fontSize=8, leading=11, textColor=colors.HexColor('#64748b')))
    return styles, base, bold


def _table(data, widths=None, font='Helvetica', bold='Helvetica-Bold', header=True):
    from reportlab.platypus import Table, TableStyle
    from reportlab.lib import colors
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0, hAlign='LEFT')
    commands = [
        ('FONTNAME', (0,0), (-1,-1), font),
        ('FONTSIZE', (0,0), (-1,-1), 8),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('GRID', (0,0), (-1,-1), 0.35, colors.HexColor('#dbe4e8')),
        ('ROWBACKGROUNDS', (0,1 if header else 0), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
        ('LEFTPADDING', (0,0), (-1,-1), 5), ('RIGHTPADDING', (0,0), (-1,-1), 5),
        ('TOPPADDING', (0,0), (-1,-1), 4), ('BOTTOMPADDING', (0,0), (-1,-1), 4),
    ]
    if header:
        commands += [('BACKGROUND', (0,0), (-1,0), colors.HexColor('#e8f3f3')), ('FONTNAME',(0,0),(-1,0),bold), ('TEXTCOLOR',(0,0),(-1,0),colors.HexColor('#123047'))]
    t.setStyle(TableStyle(commands))
    return t


def _line_chart(points: list[tuple[datetime, float]], title: str, unit: str, base_font: str):
    from reportlab.graphics.shapes import Drawing, String
    from reportlab.graphics.charts.linecharts import HorizontalLineChart
    from reportlab.lib import colors
    d = Drawing(470, 175)
    d.add(String(10, 157, f'{title} ({unit})' if unit else title, fontName=base_font, fontSize=9, fillColor=colors.HexColor('#123047')))
    if not points:
        d.add(String(10, 90, 'Недостатньо даних для графіка', fontName=base_font, fontSize=8, fillColor=colors.grey))
        return d
    chart = HorizontalLineChart()
    chart.x, chart.y, chart.height, chart.width = 45, 28, 115, 400
    chart.data = [[p[1] for p in points]]
    chart.categoryAxis.categoryNames = [p[0].strftime('%d.%m') for p in points]
    chart.categoryAxis.labels.fontName = base_font
    chart.categoryAxis.labels.fontSize = 6
    chart.valueAxis.labels.fontName = base_font
    chart.valueAxis.labels.fontSize = 6
    chart.lines[0].strokeWidth = 2
    chart.lines[0].strokeColor = colors.HexColor('#2b6678')
    values=[p[1] for p in points]
    if min(values)==max(values):
        chart.valueAxis.valueMin=min(values)-1; chart.valueAxis.valueMax=max(values)+1
    d.add(chart)
    return d


def _profile(db: Session, user_id: int) -> PatientProfile | None:
    return db.scalar(select(PatientProfile).where(PatientProfile.user_id == user_id))


def _labs(db: Session, user_id: int) -> list[LabTest]:
    return list(db.scalars(select(LabTest).where(LabTest.user_id == user_id).order_by(LabTest.collected_at.asc())).all())


def _vitals(db: Session, user_id: int) -> list[VitalMeasurement]:
    return list(db.scalars(select(VitalMeasurement).where(VitalMeasurement.user_id == user_id).order_by(VitalMeasurement.measured_at.asc())).all())


def _alerts(db: Session, user_id: int) -> list[Alert]:
    return list(db.scalars(select(Alert).where(Alert.user_id == user_id).order_by(Alert.created_at.desc())).all())


def _documents(db: Session, user_id: int) -> list[Document]:
    return list(db.scalars(select(Document).where(Document.user_id == user_id).order_by(Document.uploaded_at.asc())).all())


def _build_pdf(title: str, story: list) -> bytes:
    from reportlab.platypus import SimpleDocTemplate
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.units import mm
    buf=BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=14*mm,leftMargin=14*mm,topMargin=14*mm,bottomMargin=14*mm,title=title)
    doc.build(story)
    return buf.getvalue()


def health_summary_pdf(db: Session, user: User) -> bytes:
    from reportlab.platypus import Paragraph, Spacer
    styles, font, bold = _pdf_styles()
    p=_profile(db,user.id); labs=_labs(db,user.id); vitals=_vitals(db,user.id); alerts=_alerts(db,user.id)
    latest_lab=labs[-1] if labs else None; latest_v=vitals[-1] if vitals else None
    story=[Paragraph('MedScope — загальний звіт про стан показників',styles['MS_Title'])]
    if p:
        story += [Paragraph(f'Пацієнт: {p.first_name} {p.last_name}',styles['MS_Body']), Paragraph(f'Сформовано: {datetime.now().strftime("%d.%m.%Y %H:%M")}',styles['MS_Small']), Spacer(1,8)]
    if latest_v:
        story += [Paragraph('Останні життєві показники',styles['MS_H2'])]
        story.append(_table([
            ['Дата','Вага','АТ','Пульс','SpO₂','Температура'],
            [latest_v.measured_at.strftime('%d.%m.%Y'), _fmt(latest_v.weight_kg), f'{_fmt(latest_v.systolic)}/{_fmt(latest_v.diastolic)}', _fmt(latest_v.pulse), _fmt(latest_v.spo2), _fmt(latest_v.temperature)]
        ], font=font,bold=bold))
    if latest_lab:
        story += [Paragraph('Останнє лабораторне дослідження',styles['MS_H2']), Paragraph(f'{latest_lab.title} · {latest_lab.collected_at.strftime("%d.%m.%Y")}',styles['MS_Body'])]
        rows=[['Показник','Значення','Референс','Статус']]
        for r in latest_lab.results:
            low=r.ref_min_override if r.ref_min_override is not None else r.indicator.ref_min
            high=r.ref_max_override if r.ref_max_override is not None else r.indicator.ref_max
            unit=r.unit_override or r.indicator.unit
            status=range_status(r.value,low,high)
            rows.append([r.indicator.name,f'{_fmt(r.value)} {unit}',f'{_fmt(low)}–{_fmt(high)} {unit}',{'normal':'У межах','low':'Нижче','high':'Вище'}[status]])
        story.append(_table(rows,font=font,bold=bold))
    story += [Paragraph('Контроль показників',styles['MS_H2']), Paragraph(f'Відхилень і тенденцій у журналі: {len(alerts)}. Непереглянутих: {sum(1 for a in alerts if a.read_at is None)}.',styles['MS_Body'])]
    story += [Spacer(1,12), Paragraph('MedScope не встановлює діагнозів. Статуси відображають лише співвідношення зі збереженими референтними межами та напрямок зміни.',styles['MS_Small'])]
    return _build_pdf('MedScope health summary',story)


def lab_dynamics_pdf(db: Session, user: User) -> bytes:
    from reportlab.platypus import Paragraph, Spacer, PageBreak
    styles,font,bold=_pdf_styles(); labs=_labs(db,user.id)
    series: dict[int,dict] = {}
    for t in labs:
        for r in t.results:
            s=series.setdefault(r.indicator_id,{'name':r.indicator.name,'unit':r.unit_override or r.indicator.unit,'points':[]})
            s['points'].append((t.collected_at,float(r.value)))
    ranked=sorted(series.values(),key=lambda x:(-len(x['points']),x['name']))
    story=[Paragraph('Динаміка лабораторних показників',styles['MS_Title']),Paragraph('Графіки побудовані за збереженими результатами у хронологічному порядку.',styles['MS_Body']),Spacer(1,8)]
    for i,s in enumerate(ranked[:12]):
        pts=s['points']
        story.append(_line_chart(pts,s['name'],s['unit'],font))
        if len(pts)>=2:
            delta=pts[-1][1]-pts[0][1]
            story.append(Paragraph(f'Перше значення: {_fmt(pts[0][1])}; останнє: {_fmt(pts[-1][1])}; зміна: {delta:+g} {s["unit"]}.',styles['MS_Small']))
        story.append(Spacer(1,8))
        if i and i%4==3: story.append(PageBreak())
    if not ranked: story.append(Paragraph('Лабораторних даних ще немає.',styles['MS_Body']))
    return _build_pdf('MedScope laboratory dynamics',story)


def vitals_dynamics_pdf(db: Session, user: User) -> bytes:
    from reportlab.platypus import Paragraph, Spacer
    styles,font,bold=_pdf_styles(); vitals=_vitals(db,user.id)
    metrics=[('Вага','кг','weight_kg'),('Систолічний тиск','мм рт. ст.','systolic'),('Діастолічний тиск','мм рт. ст.','diastolic'),('Пульс','уд/хв','pulse'),('SpO₂','%','spo2'),('Температура','°C','temperature')]
    story=[Paragraph('Динаміка життєвих показників',styles['MS_Title'])]
    for title,unit,key in metrics:
        pts=[(v.measured_at,float(getattr(v,key))) for v in vitals if getattr(v,key) is not None]
        story.append(_line_chart(pts,title,unit,font));story.append(Spacer(1,6))
    return _build_pdf('MedScope vital dynamics',story)


def alerts_pdf(db: Session, user: User) -> bytes:
    from reportlab.platypus import Paragraph
    styles,font,bold=_pdf_styles(); alerts=_alerts(db,user.id)
    story=[Paragraph('Відхилення та тенденції',styles['MS_Title']),Paragraph('Фактичний журнал значень поза референтними межами та послідовних змін.',styles['MS_Body'])]
    rows=[['Дата','Тип','Повідомлення','Статус перегляду']]
    for a in alerts:
        rows.append([a.created_at.strftime('%d.%m.%Y'), 'Тенденція' if a.kind=='lab_trend' else 'Відхилення', a.title, 'Переглянуто' if a.read_at else 'Потребує перегляду'])
    story.append(_table(rows,widths=[65,70,300,90],font=font,bold=bold))
    return _build_pdf('MedScope deviations',story)


def medical_history_pdf(db: Session, user: User) -> bytes:
    from reportlab.platypus import Paragraph
    styles,font,bold=_pdf_styles(); labs=_labs(db,user.id); vitals=_vitals(db,user.id); docs=_documents(db,user.id)
    events=[]
    for t in labs: events.append((t.collected_at,'Лабораторія',t.title,f'{len(t.results)} показників'))
    for v in vitals: events.append((v.measured_at,'Життєві показники','Вимірювання',f'АТ {_fmt(v.systolic)}/{_fmt(v.diastolic)}, пульс {_fmt(v.pulse)}, вага {_fmt(v.weight_kg)}'))
    for d in docs: events.append((d.uploaded_at,'Документ',d.original_name,d.category))
    events.sort(key=lambda x:x[0])
    story=[Paragraph('Медична історія',styles['MS_Title']),Paragraph('Хронологія структурованих вимірювань, лабораторних досліджень і завантажених документів.',styles['MS_Body'])]
    rows=[['Дата','Тип','Подія','Деталі']]+[[dt.strftime('%d.%m.%Y %H:%M'),typ,title,detail] for dt,typ,title,detail in events]
    story.append(_table(rows,widths=[90,90,180,190],font=font,bold=bold))
    return _build_pdf('MedScope medical history',story)


def analytical_xlsx(db: Session, user: User) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.chart import LineChart, Reference
    from openpyxl.utils import get_column_letter

    wb=Workbook(); wb.remove(wb.active)
    labs=_labs(db,user.id); vitals=_vitals(db,user.id); alerts=_alerts(db,user.id); docs=_documents(db,user.id); p=_profile(db,user.id)
    header_fill=PatternFill('solid',fgColor='DCEEEF'); header_font=Font(bold=True,color='123047')
    def setup(ws,headers):
        ws.append(headers)
        for c in ws[1]: c.fill=header_fill;c.font=header_font;c.alignment=Alignment(horizontal='center')
        ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    def fit(ws):
        for col in range(1,ws.max_column+1):
            maxlen=max((len(str(ws.cell(r,col).value or '')) for r in range(1,min(ws.max_row,300)+1)),default=8)
            ws.column_dimensions[get_column_letter(col)].width=min(max(maxlen+2,11),42)

    ws=wb.create_sheet('Огляд'); setup(ws,['Параметр','Значення'])
    ws.append(['Пацієнт', f'{p.first_name} {p.last_name}' if p else user.email]); ws.append(['Лабораторних досліджень',len(labs)]);ws.append(['Вимірювань',len(vitals)]);ws.append(['Документів',len(docs)]);ws.append(['Сповіщень',len(alerts)]); fit(ws)

    ws=wb.create_sheet('Життєві показники'); setup(ws,['Дата','Вага, кг','Систолічний','Діастолічний','Пульс','SpO₂, %','Температура, °C'])
    for v in vitals: ws.append([v.measured_at,v.weight_kg,v.systolic,v.diastolic,v.pulse,v.spo2,v.temperature])
    fit(ws)

    ws=wb.create_sheet('Лабораторні результати'); setup(ws,['Дата','Дослідження','Показник','Код','Значення','Одиниця','Референс від','Референс до','Статус'])
    series=defaultdict(list)
    for t in labs:
        for r in t.results:
            low=r.ref_min_override if r.ref_min_override is not None else r.indicator.ref_min; high=r.ref_max_override if r.ref_max_override is not None else r.indicator.ref_max
            st=range_status(r.value,low,high);unit=r.unit_override or r.indicator.unit
            ws.append([t.collected_at,t.title,r.indicator.name,r.indicator.code,r.value,unit,low,high,st]); series[r.indicator.name].append((t.collected_at,r.value,unit))
    fit(ws)

    ws=wb.create_sheet('Відхилення'); setup(ws,['Дата','Тип','Рівень','Назва','Повідомлення','Переглянуто'])
    for a in alerts: ws.append([a.created_at,'Тенденція' if a.kind=='lab_trend' else 'Відхилення',a.severity,a.title,a.message,'Так' if a.read_at else 'Ні'])
    fit(ws)

    ws=wb.create_sheet('Динаміка'); setup(ws,['Показник','Дата','Значення','Одиниця'])
    row=2
    chart_anchor_row=2
    for name,pts in sorted(series.items(),key=lambda kv:(-len(kv[1]),kv[0]))[:12]:
        start=row
        for dt,val,unit in pts: ws.append([name,dt,val,unit]); row+=1
        if len(pts)>=2:
            chart=LineChart();chart.title=name;chart.y_axis.title=pts[0][2];chart.x_axis.title='Дата';chart.height=6;chart.width=10
            data=Reference(ws,min_col=3,min_row=start-1,max_row=row-1);cats=Reference(ws,min_col=2,min_row=start,max_row=row-1)
            chart.add_data(data,titles_from_data=True);chart.set_categories(cats)
            ws.add_chart(chart,f'F{chart_anchor_row}');chart_anchor_row+=13
    fit(ws)

    ws=wb.create_sheet('Документи'); setup(ws,['Дата','Файл','Категорія','Тип','Розмір, байт','Статус'])
    for d in docs:
        a=d.analysis
        ws.append([d.uploaded_at,d.original_name,d.category,a.document_type_label if a else '',d.size_bytes,a.status if a else (d.extraction.status if d.extraction else '')])
    fit(ws)

    buf=BytesIO();wb.save(buf);return buf.getvalue()
