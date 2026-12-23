import {FormEvent,useEffect,useMemo,useState} from 'react'
import {useMutation,useQuery,useQueryClient} from '@tanstack/react-query'
import {request,download} from '../shared/api'
import type {DocumentAnalysis,DocumentItem,Indicator,ParsedLabCandidate,ParsedVitals} from '../shared/types'

type DraftLab=ParsedLabCandidate&{
  selected:boolean
  indicator_id:number|null
  raw_name?:string
  raw_code?:string
  category?:string
  unit:string
  ref_min:number|null
  ref_max:number|null
}

const numberOrNull=(v:string|number|null|undefined)=>v===''||v===null||v===undefined?null:Number(v)
const localInputDate=(value?:string|null)=>value?value.slice(0,16):new Date().toISOString().slice(0,16)

export function DocumentsPage(){
  const qc=useQueryClient()
  const {data=[]}=useQuery({queryKey:['documents'],queryFn:()=>request<DocumentItem[]>('/documents')})
  const {data:indicators=[]}=useQuery({queryKey:['indicators'],queryFn:()=>request<Indicator[]>('/labs/indicators')})
  const [file,setFile]=useState<File|null>(null)
  const [category,setCategory]=useState('lab_report')
  const [reviewId,setReviewId]=useState<number|null>(null)
  const [raw,setRaw]=useState<{name:string;text:string;status:string}|null>(null)
  const [success,setSuccess]=useState('')

  const analysisQuery=useQuery({
    queryKey:['document-analysis',reviewId],
    queryFn:()=>request<DocumentAnalysis>(`/documents/${reviewId}/analysis`),
    enabled:reviewId!==null,
  })
  const analysis=analysisQuery.data
  const [title,setTitle]=useState('')
  const [labName,setLabName]=useState('')
  const [collectedAt,setCollectedAt]=useState(localInputDate())
  const [rows,setRows]=useState<DraftLab[]>([])
  const [vitals,setVitals]=useState<ParsedVitals>({})

  useEffect(()=>{
    if(!analysis)return
    setTitle(analysis.report_title||analysis.document_type_label||'Медичний документ')
    setLabName(analysis.lab_name||'')
    setCollectedAt(localInputDate(analysis.collected_at))
    const known=analysis.lab_candidates||[]
    const unknown=analysis.unknown_candidates||[]
    setRows([...known,...unknown].map(x=>({
      ...x,
      selected:true,
      indicator_id:x.indicator_id??null,
      raw_name:x.raw_name||x.name||'',
      raw_code:x.suggested_code||undefined,
      category:x.indicator_id?'':(analysis.document_type_label||'Автоматично розпізнані'),
      unit:x.unit||indicators.find(i=>i.id===x.indicator_id)?.unit||'',
      ref_min:x.ref_min??null,
      ref_max:x.ref_max??null,
    })))
    setVitals(analysis.vital_candidates||{})
  },[analysis,indicators])

  const upload=useMutation({
    mutationFn:async()=>{
      if(!file)throw new Error('Оберіть файл')
      const fd=new FormData();fd.append('file',file);fd.append('category',category)
      return request<DocumentItem>('/documents',{method:'POST',body:fd})
    },
    onSuccess:(doc)=>{
      setFile(null);setSuccess('Документ завантажено та проаналізовано.')
      qc.invalidateQueries({queryKey:['documents']})
      if(doc.analysis_status==='ready'||doc.analysis_status==='imported')setReviewId(doc.id)
    }
  })
  const del=useMutation({mutationFn:(id:number)=>request(`/documents/${id}`,{method:'DELETE'}),onSuccess:()=>{qc.invalidateQueries({queryKey:['documents']});qc.invalidateQueries({queryKey:['summary']})}})
  const reanalyze=useMutation({mutationFn:(id:number)=>request<DocumentAnalysis>(`/documents/${id}/reanalyze`,{method:'POST'}),onSuccess:(a)=>{qc.invalidateQueries({queryKey:['documents']});qc.setQueryData(['document-analysis',a.document_id],a);setReviewId(a.document_id)}})
  const importer=useMutation({
    mutationFn:()=>{
      if(!reviewId)throw new Error('Документ не обрано')
      const selected=rows.filter(r=>r.selected&&Number.isFinite(Number(r.value)))
      const vitalPayload:any={measured_at:new Date(collectedAt).toISOString()}
      for(const key of ['weight_kg','systolic','diastolic','pulse','spo2','temperature'] as const){const v=vitals[key];if(v!==null&&v!==undefined&&v!=='' as any)vitalPayload[key]=Number(v)}
      const hasVital=Object.keys(vitalPayload).length>1
      return request(`/documents/${reviewId}/import`,{
        method:'POST',
        body:JSON.stringify({
          report_title:title,
          lab_name:labName||null,
          collected_at:new Date(collectedAt).toISOString(),
          lab_results:selected.map(r=>({
            indicator_id:r.indicator_id||null,
            raw_name:r.indicator_id?null:(r.raw_name||r.name||'Новий показник'),
            raw_code:r.indicator_id?null:(r.raw_code||null),
            category:r.indicator_id?null:(r.category||'Автоматично розпізнані'),
            value:Number(r.value),
            unit_override:r.unit||null,
            ref_min_override:r.ref_min,
            ref_max_override:r.ref_max,
          })),
          vital:hasVital?vitalPayload:null,
        })
      })
    },
    onSuccess:()=>{
      setSuccess('Підтверджені дані додано до медичної історії.')
      setReviewId(null)
      for(const key of [['documents'],['labs'],['summary'],['alerts'],['alert-summary'],['indicators']] as const)qc.invalidateQueries({queryKey:[...key]})
    }
  })

  const selectedCount=rows.filter(r=>r.selected).length
  const abnormalCount=rows.filter(r=>r.selected&&statusFor(r.value,r.ref_min,r.ref_max)!=='normal').length
  const unknownCount=rows.filter(r=>r.selected&&!r.indicator_id).length
  const currentDoc=useMemo(()=>data.find(d=>d.id===reviewId),[data,reviewId])
  const hasStructured=selectedCount>0||Object.values(vitals).some(v=>v!==null&&v!==undefined)

  async function submit(e:FormEvent){e.preventDefault();setSuccess('');upload.mutate()}
  async function viewText(d:DocumentItem){const x=await request<{status:string;text:string}>(`/documents/${d.id}/extraction`);setRaw({name:d.original_name,text:x.text,status:x.status})}
  function updateRow(index:number,patch:Partial<DraftLab>){setRows(rows.map((r,i)=>i===index?{...r,...patch}:r))}
  function changeIndicator(index:number,id:number){
    if(!id){updateRow(index,{indicator_id:null});return}
    const ind=indicators.find(x=>x.id===id)
    updateRow(index,{indicator_id:id,code:ind?.code,name:ind?.name,unit:ind?.unit||'',ref_min:ind?.ref_min??null,ref_max:ind?.ref_max??null})
  }
  function setVital(key:keyof ParsedVitals,value:string){setVitals({...vitals,[key]:value===''?null:Number(value)})}

  return <>
    <header className="page-header"><div><span className="eyebrow">МЕДИЧНІ ДОКУМЕНТИ</span><h1>Імпорт та розпізнавання</h1><p>Завантажте PDF, скан, фото, DOCX або TXT. MedScope визначить тип документа, витягне структуровані показники там, де це можливо, і збереже дані лише після вашої перевірки.</p></div></header>
    {success&&<div className="success-box page-message">{success}</div>}

    <div className="documents-layout">
      <form className="panel upload-panel" onSubmit={submit}>
        <div className="step-caption">Крок 1</div><h2>Завантажити документ</h2>
        <div className="dropzone"><input type="file" accept=".pdf,.docx,.txt,.png,.jpg,.jpeg" onChange={e=>setFile(e.target.files?.[0]||null)}/><strong>{file?.name||'Оберіть PDF, DOCX, TXT або зображення'}</strong><small>Скановані PDF та зображення проходять OCR. До 15 MB.</small></div>
        <label>Категорія<select value={category} onChange={e=>setCategory(e.target.value)}><option value="lab_report">Лабораторний звіт</option><option value="imaging">УЗД / КТ / МРТ / рентген</option><option value="discharge">Виписка / епікриз</option><option value="doctor_note">Висновок лікаря</option><option value="other">Інший медичний документ</option></select></label>
        {upload.error&&<div className="error-box">{upload.error.message}</div>}
        <button className="primary full" disabled={!file||upload.isPending}>{upload.isPending?'Вилучення та аналіз…':'Завантажити й проаналізувати'}</button>
        <p className="form-help">Лабораторні результати не потрапляють в історію автоматично: ви підтверджуєте кожне розпізнане значення.</p>
      </form>

      <section className="panel">
        <div className="panel-head"><div><div className="step-caption">Крок 2</div><h2>Оброблені файли</h2></div><span>{data.length}</span></div>
        <div className="file-list">{data.map(d=><div className="file-row detailed" key={d.id}>
          <div className="file-icon">{d.original_name.split('.').pop()?.toUpperCase()}</div>
          <div className="grow"><strong>{d.original_name}</strong><small>{new Date(d.uploaded_at).toLocaleString('uk-UA')} · {(d.size_bytes/1024).toFixed(1)} KB · {d.document_type_label||categoryName(d.category)}</small><div className="file-summary">{documentSummary(d)}</div></div>
          <span className={`status ${analysisClass(d.analysis_status)}`}>{analysisLabel(d)}</span>
          {(d.analysis_status==='ready'||d.analysis_status==='imported')&&<button className="primary compact" onClick={()=>setReviewId(d.id)}>{d.analysis_status==='imported'?'Результат':'Переглянути'}</button>}
          {d.analysis_status==='no_results'&&<button className="secondary small" onClick={()=>reanalyze.mutate(d.id)}>Повторити аналіз</button>}
          <button className="secondary small" onClick={()=>viewText(d)}>Текст</button>
          <button className="secondary small" onClick={()=>download(`/documents/${d.id}/download`,d.original_name)}>Файл</button>
          <button className="danger-link" onClick={()=>del.mutate(d.id)}>Видалити</button>
        </div>)}</div>
        {!data.length&&<div className="empty">Документів ще немає. Для демонстрації почніть із лабораторного звіту або медичного висновку.</div>}
      </section>
    </div>

    {reviewId&&<section className="panel review-panel">
      <div className="review-head"><div><div className="step-caption">Крок 3</div><h2>{analysis?.status==='imported'?'Імпортований результат':'Перевірка розпізнаних даних'}</h2><p>{currentDoc?.original_name}</p></div><button className="secondary small" onClick={()=>setReviewId(null)}>Закрити</button></div>
      {analysisQuery.isLoading&&<div className="empty">Завантаження результатів…</div>}
      {analysisQuery.error&&<div className="error-box">{analysisQuery.error.message}</div>}
      {analysis&&<>
        <div className="document-recognition-banner"><div><small>Розпізнаний тип</small><strong>{analysis.document_type_label||'Інший медичний документ'}</strong></div><div><small>Структурованих значень</small><strong>{analysis.detected_count}</strong></div><div><small>Поза референсом</small><strong>{analysis.warnings_count}</strong></div><div><small>Нових назв</small><strong>{unknownCount}</strong></div></div>
        {analysis.status==='no_results'&&<div className="empty"><strong>Структурованих лабораторних значень не знайдено.</strong><br/>Документ і вилучений текст збережено. Для УЗД, ЕКГ, КТ/МРТ, виписок та висновків це нормальний сценарій: MedScope не вигадує числові показники або діагнози.</div>}
        {analysis.status!=='no_results'&&<>
          <div className="review-meta">
            <label>Назва документа / дослідження<input value={title} onChange={e=>setTitle(e.target.value)} disabled={analysis.status==='imported'}/></label>
            <label>Лабораторія / заклад<input value={labName} onChange={e=>setLabName(e.target.value)} placeholder="Не вказано" disabled={analysis.status==='imported'}/></label>
            <label>Дата дослідження<input type="datetime-local" value={collectedAt} onChange={e=>setCollectedAt(e.target.value)} disabled={analysis.status==='imported'}/></label>
          </div>
          {hasStructured&&<div className="review-summary"><strong>{selectedCount} показників обрано</strong><span>{abnormalCount} поза вказаними референтними межами</span><span>{unknownCount} нових назв можна додати до довідника</span></div>}

          {rows.length>0&&<><h3 className="subsection-title">Лабораторні показники</h3>
          <div className="table-wrap"><table className="review-table"><thead><tr><th></th><th>Показник</th><th>Значення</th><th>Од.</th><th>Референс від</th><th>до</th><th>Статус</th></tr></thead><tbody>{rows.map((r,i)=>{const status=statusFor(Number(r.value),r.ref_min,r.ref_max);return <tr key={`${r.indicator_id??'new'}-${i}`} className={!r.selected?'muted-row':''}>
            <td><input className="row-check" type="checkbox" checked={r.selected} onChange={e=>updateRow(i,{selected:e.target.checked})} disabled={analysis.status==='imported'}/></td>
            <td><select value={r.indicator_id??0} onChange={e=>changeIndicator(i,Number(e.target.value))} disabled={analysis.status==='imported'}><option value={0}>Новий показник: {r.raw_name||r.name}</option>{indicators.map(ind=><option key={ind.id} value={ind.id}>{ind.category} · {ind.name} ({ind.unit})</option>)}</select>{!r.indicator_id&&<small className="table-sub">Буде додано до довідника після підтвердження</small>}</td>
            <td><input type="number" step="any" value={r.value} onChange={e=>updateRow(i,{value:Number(e.target.value)})} disabled={analysis.status==='imported'}/></td>
            <td><input value={r.unit||''} onChange={e=>updateRow(i,{unit:e.target.value})} disabled={analysis.status==='imported'}/></td>
            <td><input type="number" step="any" value={r.ref_min??''} onChange={e=>updateRow(i,{ref_min:numberOrNull(e.target.value)})} disabled={analysis.status==='imported'}/></td>
            <td><input type="number" step="any" value={r.ref_max??''} onChange={e=>updateRow(i,{ref_max:numberOrNull(e.target.value)})} disabled={analysis.status==='imported'}/></td>
            <td><span className={`status ${status==='normal'?'good':'attention'}`}>{statusName(status)}</span></td>
          </tr>})}</tbody></table></div></>}

          {Object.values(vitals).some(v=>v!==null&&v!==undefined)&&<><h3 className="subsection-title">Життєві показники з документа</h3>
          <div className="vital-review-grid">
            <VitalField label="Вага, кг" value={vitals.weight_kg} onChange={v=>setVital('weight_kg',v)} disabled={analysis.status==='imported'}/>
            <VitalField label="Систолічний тиск" value={vitals.systolic} onChange={v=>setVital('systolic',v)} disabled={analysis.status==='imported'}/>
            <VitalField label="Діастолічний тиск" value={vitals.diastolic} onChange={v=>setVital('diastolic',v)} disabled={analysis.status==='imported'}/>
            <VitalField label="Пульс" value={vitals.pulse} onChange={v=>setVital('pulse',v)} disabled={analysis.status==='imported'}/>
            <VitalField label="SpO₂, %" value={vitals.spo2} onChange={v=>setVital('spo2',v)} disabled={analysis.status==='imported'}/>
            <VitalField label="Температура, °C" value={vitals.temperature} onChange={v=>setVital('temperature',v)} disabled={analysis.status==='imported'}/>
          </div></>}
          {analysis.status!=='imported'&&hasStructured&&<div className="import-footer"><div><strong>Перевірте значення перед збереженням</strong><p>Після підтвердження вони з’являться в «Аналізах», «Динаміці», «Контролі показників» та звітах.</p></div><button className="primary" onClick={()=>importer.mutate()} disabled={importer.isPending||!hasStructured}>{importer.isPending?'Імпорт…':'Додати до медичної історії'}</button></div>}
          {!hasStructured&&<div className="medical-note">Для цього типу документа MedScope зберігає оригінал і вилучений текст, але не створює лабораторні результати без числових даних і референтних меж.</div>}
          {importer.error&&<div className="error-box">{importer.error.message}</div>}
          {analysis.status==='imported'&&<div className="success-box">Структуровані дані з цього документа вже підтверджені та додані до медичної історії.</div>}
        </>}
      </>}
    </section>}

    {raw&&<section className="panel extraction"><div className="panel-head"><div><h2>Вилучений текст документа</h2><span>{raw.name} · {raw.status}</span></div><button className="secondary small" onClick={()=>setRaw(null)}>Закрити</button></div><p className="form-help">Для лабораторних звітів текст використовується для структурного розпізнавання. Для УЗД, ЕКГ, КТ/МРТ, виписок і висновків він зберігається як доступний для перегляду зміст без автоматичної постановки діагнозу.</p><pre>{raw.text||'Текст не знайдено або OCR недоступний.'}</pre></section>}
  </>
}

function VitalField({label,value,onChange,disabled}:{label:string;value:any;onChange:(v:string)=>void;disabled:boolean}){return <label>{label}<input type="number" step="any" value={value??''} onChange={e=>onChange(e.target.value)} disabled={disabled}/></label>}
function categoryName(v:string){return v==='lab_report'?'Лабораторний звіт':v==='discharge'?'Виписка':v==='imaging'?'Візуалізаційне дослідження':v==='doctor_note'?'Висновок лікаря':'Інше'}
function analysisClass(v?:string|null){return v==='imported'?'good':v==='ready'?'attention':v==='failed'?'low':'neutral'}
function analysisLabel(d:DocumentItem){if(d.analysis_status==='imported')return 'Імпортовано';if(d.analysis_status==='ready')return d.detected_count?'Потрібна перевірка':'Тип розпізнано';if(d.analysis_status==='no_results')return 'Збережено';if(d.analysis_status==='failed')return 'Помилка';return d.extraction_status==='done'?'Текст вилучено':d.extraction_status||'—'}
function documentSummary(d:DocumentItem){if(d.analysis_status==='ready'&&d.detected_count)return `Розпізнано ${d.detected_count} структурованих значень · ${d.warnings_count} поза референсом`;if(d.analysis_status==='ready')return `${d.document_type_label||'Медичний документ'} · текст доступний для перегляду`;if(d.analysis_status==='imported')return `Підтверджено користувачем · ${d.detected_count} структурованих значень`;if(d.analysis_status==='no_results')return 'Файл і вилучений текст збережено; структуровані значення не знайдено';return 'Документ збережено'}
function statusFor(value:number,low:number|null,high:number|null){if(low!==null&&value<low)return'low';if(high!==null&&value>high)return'high';return'normal'}
function statusName(s:string){return s==='low'?'Нижче':s==='high'?'Вище':'У межах'}
