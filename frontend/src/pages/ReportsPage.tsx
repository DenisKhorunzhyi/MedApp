import {download} from '../shared/api'

type Report={title:string;description:string;format:string;endpoint:string;filename:string}
const reports:Report[]=[
  {title:'Загальний звіт про стан показників',description:'Останні життєві показники, останній лабораторний профіль, кількість відхилень і короткий підсумок контролю.',format:'PDF',endpoint:'/reports/health-summary.pdf',filename:'medscope-health-summary.pdf'},
  {title:'Динаміка лабораторних показників',description:'Графіки повторних лабораторних значень у часі та зміна між першим і останнім вимірюванням.',format:'PDF',endpoint:'/reports/lab-dynamics.pdf',filename:'medscope-lab-dynamics.pdf'},
  {title:'Динаміка життєвих показників',description:'Графіки ваги, артеріального тиску, пульсу, SpO₂ та температури.',format:'PDF',endpoint:'/reports/vitals-dynamics.pdf',filename:'medscope-vitals-dynamics.pdf'},
  {title:'Відхилення та тенденції',description:'Журнал значень поза референтними межами та послідовних змін лабораторних показників.',format:'PDF',endpoint:'/reports/alerts.pdf',filename:'medscope-deviations.pdf'},
  {title:'Медична історія',description:'Єдина хронологія лабораторних досліджень, життєвих вимірювань і завантажених документів.',format:'PDF',endpoint:'/reports/medical-history.pdf',filename:'medscope-medical-history.pdf'},
  {title:'Повний аналітичний файл',description:'Excel-книга з окремими аркушами: огляд, життєві показники, лабораторія, відхилення, динаміка та документи.',format:'XLSX',endpoint:'/reports/health-data.xlsx',filename:'medscope-analytics.xlsx'},
]

export function ReportsPage(){return <>
  <header className="page-header"><div><span className="eyebrow">ЗВІТИ</span><h1>Звіти та експорт</h1><p>Готові документи для демонстрації динаміки, медичної історії та структурованих результатів.</p></div></header>
  <section className="panel reports-list">
    <div className="panel-head"><div><h2>Доступні звіти</h2><span>5 PDF-звітів і 1 аналітична Excel-книга</span></div></div>
    {reports.map((r,i)=><div className="report-row" key={r.endpoint}><div className="report-number">{String(i+1).padStart(2,'0')}</div><div className="grow"><div className="report-title-line"><strong>{r.title}</strong><span className="file-format">{r.format}</span></div><p>{r.description}</p></div><button className="primary compact" onClick={()=>download(r.endpoint,r.filename)}>Завантажити</button></div>)}
  </section>
  <section className="panel raw-export"><div><h2>Технічний сирий експорт</h2><p>CSV залишається для сумісності з іншими системами. Використовується розділювач «;», тому файл коректніше відкривається у локалізованому Excel.</p></div><button className="secondary" onClick={()=>download('/reports/health-data.csv','health-data.csv')}>Завантажити CSV</button></section>
  <div className="medical-note">Перед передачею звітів третім особам перевірте, що ви свідомо погоджуєтесь на розкриття персональних медичних даних.</div>
</>}
