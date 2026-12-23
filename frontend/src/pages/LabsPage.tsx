import {FormEvent,useEffect,useState} from 'react'
import {useMutation,useQuery,useQueryClient} from '@tanstack/react-query'
import {Link,useSearchParams} from 'react-router-dom'
import {request} from '../shared/api'
import type {Indicator,LabTest} from '../shared/types'

type Draft={indicator_id:string;value:string}

export function LabsPage(){
  const qc=useQueryClient(); const [searchParams]=useSearchParams(); const targetId=Number(searchParams.get('test')||0)
  const {data:indicators=[]}=useQuery({queryKey:['indicators'],queryFn:()=>request<Indicator[]>('/labs/indicators')})
  const {data:tests=[]}=useQuery({queryKey:['labs'],queryFn:()=>request<LabTest[]>('/labs/tests')})
  const [manual,setManual]=useState(false)
  const [title,setTitle]=useState('Загальний аналіз крові');const [lab,setLab]=useState('');const [date,setDate]=useState(new Date().toISOString().slice(0,16));const [rows,setRows]=useState<Draft[]>([{indicator_id:'',value:''}])
  useEffect(()=>{if(!targetId)return;const node=document.getElementById(`lab-test-${targetId}`);if(node)setTimeout(()=>node.scrollIntoView({behavior:'smooth',block:'center'}),50)},[targetId,tests])
  const create=useMutation({mutationFn:(x:any)=>request('/labs/tests',{method:'POST',body:JSON.stringify(x)}),onSuccess:()=>{setRows([{indicator_id:'',value:''}]);setManual(false);qc.invalidateQueries({queryKey:['labs']});qc.invalidateQueries({queryKey:['summary']});qc.invalidateQueries({queryKey:['alerts']})}})
  function submit(e:FormEvent){e.preventDefault();const results=rows.filter(r=>r.indicator_id&&r.value!=='').map(r=>({indicator_id:Number(r.indicator_id),value:Number(r.value)}));if(!results.length)return;create.mutate({title,lab_name:lab||null,collected_at:new Date(date).toISOString(),results})}
  return <>
    <header className="page-header"><div><span className="eyebrow">ЛАБОРАТОРНА ІСТОРІЯ</span><h1>Аналізи</h1><p>Підтверджені структуровані результати. Референси з документів зберігаються разом із конкретним дослідженням.</p></div><div className="button-row"><Link className="primary link-as-button" to="/documents">Імпортувати з документа</Link><button className="secondary" onClick={()=>setManual(!manual)}>{manual?'Закрити ручне введення':'Ввести вручну'}</button></div></header>

    {manual&&<form className="panel manual-lab-form" onSubmit={submit}><div className="panel-head"><div><h2>Ручне введення</h2><span>Використовуйте, якщо документа немає.</span></div></div><div className="manual-grid"><label>Назва<input value={title} onChange={e=>setTitle(e.target.value)} required/></label><label>Лабораторія<input value={lab} onChange={e=>setLab(e.target.value)}/></label><label>Дата забору<input type="datetime-local" value={date} onChange={e=>setDate(e.target.value)} required/></label></div><div className="result-builder">{rows.map((r,i)=><div className="result-row" key={i}><select value={r.indicator_id} onChange={e=>setRows(rows.map((x,j)=>j===i?{...x,indicator_id:e.target.value}:x))}><option value="">Оберіть показник</option>{indicators.map(x=><option key={x.id} value={x.id}>{x.category} · {x.name} ({x.unit})</option>)}</select><input placeholder="Значення" type="number" step="any" value={r.value} onChange={e=>setRows(rows.map((x,j)=>j===i?{...x,value:e.target.value}:x))}/><button type="button" className="icon-button" onClick={()=>setRows(rows.filter((_,j)=>j!==i))}>×</button></div>)}</div><div className="button-row"><button type="button" className="secondary" onClick={()=>setRows([...rows,{indicator_id:'',value:''}])}>+ Додати показник</button><button className="primary">Зберегти дослідження</button></div>{create.error&&<div className="error-box">{create.error.message}</div>}</form>}

    <section className="panel lab-history-panel"><div className="panel-head"><h2>Історія досліджень</h2><span>{tests.length}</span></div>
      {tests.map(t=>{const abnormal=t.results.filter(r=>r.status!=='normal').length;return <article id={`lab-test-${t.id}`} className={`lab-card ${targetId===t.id?'targeted':''}`} key={t.id}><div className="lab-card-head"><div><strong>{t.title}</strong><small>{new Date(t.collected_at).toLocaleDateString('uk-UA')} · {t.lab_name||'лабораторія не вказана'}{t.source_document_id?' · імпортовано з документа':''}</small></div><span className={`status ${abnormal?'attention':'good'}`}>{abnormal?`${abnormal} поза референсом`:'Без позначених відхилень'}</span></div><div className="table-wrap"><table><thead><tr><th>Показник</th><th>Значення</th><th>Референс</th><th>Статус</th></tr></thead><tbody>{t.results.map(r=><tr key={r.id}><td><strong>{r.name}</strong><small className="table-sub">{r.code}</small></td><td>{r.value} {r.unit}</td><td>{r.ref_min??'—'} – {r.ref_max??'—'} {r.unit}</td><td><span className={`status ${r.severity==='marked'?'marked':r.status==='normal'?'good':'attention'}`}>{resultStatus(r.status,r.severity)}</span></td></tr>)}</tbody></table></div></article>})}
      {!tests.length&&<div className="empty"><strong>Лабораторної історії ще немає.</strong><br/>Завантажте лабораторний PDF або фото — MedScope запропонує розпізнані значення для перевірки.</div>}
    </section>
    <div className="medical-note">Статус показує лише відношення результату до збереженого референтного інтервалу. Клінічну інтерпретацію результатів виконує медичний фахівець.</div>
  </>
}
function resultStatus(status:string,severity:string){if(severity==='marked')return'Виражене відхилення';if(status==='low')return'Нижче референсу';if(status==='high')return'Вище референсу';return'У межах'}
