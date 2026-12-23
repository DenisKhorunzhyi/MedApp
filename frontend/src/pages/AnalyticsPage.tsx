import {useEffect,useMemo,useState} from 'react'
import {useQuery} from '@tanstack/react-query'
import {request} from '../shared/api'
import type {LabSeries} from '../shared/types'
import {ResponsiveContainer,LineChart,Line,XAxis,YAxis,CartesianGrid,Tooltip,Legend,ReferenceLine} from 'recharts'

type Point={date:string;value:number}
type Summary={trends:Record<string,Point[]>;abnormal_lab_results:any[];counts:any;lab_series:LabSeries[]}

export function AnalyticsPage(){
  const {data}=useQuery({queryKey:['summary'],queryFn:()=>request<Summary>('/analytics/summary')})
  const [indicatorId,setIndicatorId]=useState<number|null>(null)
  useEffect(()=>{if(data?.lab_series.length&&!indicatorId)setIndicatorId(data.lab_series[0].indicator_id)},[data,indicatorId])
  const selected=useMemo(()=>data?.lab_series.find(x=>x.indicator_id===indicatorId),[data,indicatorId])
  if(!data)return <div className="center-screen">Завантаження…</div>
  return <>
    <header className="page-header"><div><span className="eyebrow">ДИНАМІКА</span><h1>Зміни показників у часі</h1><p>Порівнюйте власні вимірювання та лабораторні результати між різними датами.</p></div></header>

    <section className="panel lab-trend-panel">
      <div className="panel-head"><div><h2>Лабораторний показник</h2><span>Оберіть показник, щоб побачити його історію</span></div>{data.lab_series.length>0&&<select className="indicator-select" value={indicatorId??''} onChange={e=>setIndicatorId(Number(e.target.value))}>{data.lab_series.map(x=><option key={x.indicator_id} value={x.indicator_id}>{x.name} ({x.unit})</option>)}</select>}</div>
      {selected?<LabTrend series={selected}/>:<div className="empty">Ще немає повторних лабораторних значень для побудови динаміки.</div>}
    </section>

    <div className="chart-grid vital-chart-grid"><Chart title="Вага" data={data.trends.weight} unit="кг"/><Chart title="Артеріальний тиск" data={merge(data.trends.systolic,data.trends.diastolic)} unit="мм рт. ст." multi/><Chart title="Пульс" data={data.trends.pulse} unit="уд/хв"/><Chart title="SpO₂" data={data.trends.spo2} unit="%"/><Chart title="Температура" data={data.trends.temperature} unit="°C"/></div>

    <section className="panel"><div className="panel-head"><h2>Усі лабораторні значення поза референтним діапазоном</h2><span>{data.abnormal_lab_results.length}</span></div><div className="table-wrap"><table><thead><tr><th>Дата</th><th>Дослідження</th><th>Показник</th><th>Значення</th><th>Референс</th><th>Статус</th></tr></thead><tbody>{data.abnormal_lab_results.map((r:any,i)=><tr key={i}><td>{new Date(r.collected_at).toLocaleDateString('uk-UA')}</td><td>{r.title}</td><td>{r.name}</td><td>{r.value} {r.unit}</td><td>{r.ref_min??'—'} – {r.ref_max??'—'}</td><td><span className={`status ${r.severity==='marked'?'marked':'attention'}`}>{r.status==='high'?'Вище':r.status==='low'?'Нижче':'У межах'}</span></td></tr>)}</tbody></table></div><div className="medical-note">Графіки відображають збережену історію. Послідовне зростання або зниження трьох лабораторних значень створює запис у «Контролі показників», але не оцінюється як покращення чи погіршення стану.</div></section>
  </>
}

function LabTrend({series}:{series:LabSeries}){
  const points=series.points.map(p=>({...p,label:new Date(p.date).toLocaleDateString('uk-UA')}))
  const latest=series.points[series.points.length-1]
  return <div className="lab-trend-layout"><div className="lab-trend-chart">{points.length?<ResponsiveContainer width="100%" height={300}><LineChart data={points}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="label" tick={{fontSize:12}}/><YAxis tick={{fontSize:12}} domain={['auto','auto']}/><Tooltip formatter={(value:any)=>[`${value} ${series.unit}`,series.name]}/>{latest?.ref_min!=null&&<ReferenceLine y={latest.ref_min} stroke="#b48949" strokeDasharray="5 5" label="нижня межа"/>}{latest?.ref_max!=null&&<ReferenceLine y={latest.ref_max} stroke="#b48949" strokeDasharray="5 5" label="верхня межа"/>}<Line type="monotone" dataKey="value" name={series.name} stroke="#315f72" strokeWidth={2.5}/></LineChart></ResponsiveContainer>:<div className="empty">Недостатньо даних.</div>}</div><div className="lab-trend-table"><strong>{series.name}</strong><small>{series.unit}</small>{[...series.points].reverse().slice(0,6).map((p,i)=><div className="history-point" key={i}><span>{new Date(p.date).toLocaleDateString('uk-UA')}</span><b>{p.value} {series.unit}</b><span className={`status ${p.status==='normal'?'good':'attention'}`}>{p.status==='normal'?'У межах':p.status==='low'?'Нижче':'Вище'}</span></div>)}</div></div>
}
function Chart({title,data,unit,multi=false}:{title:string;data:any[];unit:string;multi?:boolean}){const normalized=multi?data:data.map((p:any)=>({...p,label:new Date(p.date).toLocaleDateString('uk-UA')}));return <section className="panel chart-panel"><div className="panel-head"><h2>{title}</h2><span>{unit}</span></div>{normalized.length?<ResponsiveContainer width="100%" height={240}><LineChart data={normalized}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="label" tick={{fontSize:12}}/><YAxis tick={{fontSize:12}}/><Tooltip/><Legend/>{multi?<><Line type="monotone" dataKey="systolic" name="Систолічний" stroke="#315f72" strokeWidth={2}/><Line type="monotone" dataKey="diastolic" name="Діастолічний" stroke="#9b6a3f" strokeWidth={2}/></>:<Line type="monotone" dataKey="value" name={title} stroke="#315f72" strokeWidth={2}/>}</LineChart></ResponsiveContainer>:<div className="empty">Недостатньо даних.</div>}</section>}
function merge(a:Point[],b:Point[]){const m=new Map<string,any>();for(const p of a){const label=new Date(p.date).toLocaleDateString('uk-UA');m.set(label,{label,systolic:p.value})}for(const p of b){const label=new Date(p.date).toLocaleDateString('uk-UA');m.set(label,{...(m.get(label)||{label}),diastolic:p.value})}return [...m.values()]}
