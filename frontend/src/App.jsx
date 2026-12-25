import {useState} from 'react';
import {AreaChart,Area,XAxis,YAxis,Tooltip,ResponsiveContainer,BarChart,Bar,CartesianGrid} from 'recharts';
import {GitBranch,Search,GitCommit,Users,Star,GitFork,AlertCircle,GitPullRequest,Activity,ExternalLink,ShieldCheck,Clock3} from 'lucide-react';
const API=(import.meta.env.VITE_API_URL||'http://127.0.0.1:8000').replace(/\/$/,'');
const number=n=>new Intl.NumberFormat().format(n||0);
const date=s=>s?new Date(s).toLocaleDateString(): 'Unknown';
function Stat({icon:Icon,label,value,sub}){return <div className="stat"><div className="stat-top"><span>{label}</span><Icon size={17}/></div><strong>{number(value)}</strong><small>{sub}</small></div>}
export default function App(){
 const[url,setUrl]=useState('https://GitBranch.com/facebook/react'),[data,setData]=useState(null),[loading,setLoading]=useState(false),[error,setError]=useState('');
 async function run(e){e?.preventDefault();setLoading(true);setError('');setData(null);try{const r=await fetch(`${API}/api/analyze`,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});const body=await r.json();if(!r.ok)throw new Error(body.detail||'Analysis failed');setData(body)}catch(err){setError(err.message||'Could not connect to GitScope API. Is the backend running?')}finally{setLoading(false)}}
 const r=data?.repository,s=data?.summary,h=data?.health;
 return <main className="shell">
  <nav><div className="brand"><span className="brand-icon"><GitBranch size={22}/></span> GitScope <em>REPOSITORY INTELLIGENCE</em></div><a href="https://docs.GitBranch.com/en/rest" target="_blank">GitBranch API docs <ExternalLink size={13}/></a></nav>
  <section className="hero"><div className="eyebrow"><span className="pulse"/> DEVELOPER ANALYTICS PLATFORM</div><h1>Understand the health<br/><span>behind the code.</span></h1><p>Explore repository activity, contributor patterns, and project momentum with one URL.</p>
   <form className="search" onSubmit={run}><GitBranch size={19}/><input value={url} onChange={e=>setUrl(e.target.value)} placeholder="https://GitBranch.com/owner/repository"/><button disabled={loading||!url.trim()}>{loading?'Analysing…':<><Search size={16}/> Analyse repo</>}</button></form>
   {error&&<div className="error"><AlertCircle size={16}/>{error}</div>}
   <div className="hint">Try a public repository · Example: facebook/react</div>
  </section>
  {data&&<section className="results">
   <div className="repo-head"><div><div className="eyebrow">ANALYSIS REPORT</div><h2>{r.name}</h2><p>{r.description||'No repository description provided.'}</p><a href={r.url} target="_blank">{r.url} <ExternalLink size={13}/></a></div><div className="health"><div className="health-ring" style={{'--score':`${h.score*3.6}deg`}}><div><b>{h.score}</b><small>/100</small></div></div><strong>{h.grade}</strong><small>Repository health score</small></div></div>
   <div className="stats">
    <Stat icon={Star} label="Stars" value={r.stars} sub="Community interest"/><Stat icon={GitFork} label="Forks" value={r.forks} sub="Repository forks"/><Stat icon={GitCommit} label="Commits" value={s.commits_last_year} sub="Last 12 months"/><Stat icon={Users} label="Contributors" value={s.contributors} sub="Contributor accounts"/><Stat icon={AlertCircle} label="Open issues" value={s.open_issues} sub={`${s.closed_issues} closed`}/><Stat icon={GitPullRequest} label="Open PRs" value={s.open_prs} sub={`${s.merged_prs} merged`}/>
   </div>
   <div className={`notice ${s.inactive?'warning':'success'}`}><Activity size={18}/><div><b>{s.inactive?'Low recent activity detected':'Recent repository activity'}</b><span>{s.inactive?`No push activity for ${s.days_inactive} days. This repository may be inactive.`:`Last push: ${date(r.pushed_at)} (${s.days_inactive} days ago).`}</span></div><span className="status">{s.inactive?'INACTIVE':'ACTIVE'}</span></div>
   <div className="charts">
    <article className="panel"><div className="panel-title"><div><h3>Commit activity</h3><p>Monthly commits · last 12 months</p></div><GitCommit/></div><div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={data.timeline}><defs><linearGradient id="fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#8b7cff" stopOpacity={.35}/><stop offset="95%" stopColor="#8b7cff" stopOpacity={0}/></linearGradient></defs><CartesianGrid strokeDasharray="3 3" stroke="#252d43"/><XAxis dataKey="month" tick={{fill:'#8791aa',fontSize:11}} axisLine={false} tickLine={false}/><YAxis allowDecimals={false} tick={{fill:'#8791aa',fontSize:11}} axisLine={false} tickLine={false}/><Tooltip contentStyle={{background:'#151c30',border:'1px solid #303a55',borderRadius:10}}/><Area type="monotone" dataKey="commits" stroke="#9b8cff" strokeWidth={2.5} fill="url(#fill)"/></AreaChart></ResponsiveContainer></div></article>
    <article className="panel"><div className="panel-title"><div><h3>Most active contributors</h3><p>Commits in sampled history</p></div><Users/></div><div className="chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={data.most_active} layout="vertical" margin={{left:8,right:18}}><CartesianGrid strokeDasharray="3 3" stroke="#252d43" horizontal={false}/><XAxis type="number" tick={{fill:'#8791aa',fontSize:11}} axisLine={false} tickLine={false}/><YAxis type="category" dataKey="login" width={90} tick={{fill:'#aeb7cc',fontSize:11}} axisLine={false} tickLine={false}/><Tooltip contentStyle={{background:'#151c30',border:'1px solid #303a55',borderRadius:10}}/><Bar dataKey="commits" fill="#55c5b2" radius={[0,5,5,0]}/></BarChart></ResponsiveContainer></div></article>
   </div>
   <div className="lower">
    <article className="panel"><div className="panel-title"><div><h3>Health score breakdown</h3><p>Transparent weighted metrics</p></div><ShieldCheck/></div>{h.components.map(c=><div className="metric" key={c.name}><div><b>{c.name}</b><span>{c.score}/{c.out_of}</span></div><div className="track"><i style={{width:`${c.score/c.out_of*100}%`}}/></div><small>{c.explanation}</small></div>)}</article>
    <article className="panel"><div className="panel-title"><div><h3>Contributor leaderboard</h3><p>GitBranch contribution totals</p></div><Users/></div>{data.contributors.slice(0,7).map((c,i)=><div className="person" key={c.login}><span className="rank">{String(i+1).padStart(2,'0')}</span><img src={c.avatar} alt=""/><a href={c.url} target="_blank">{c.login}</a><b>{number(c.contributions)}</b></div>)}</article>
   </div>
   <article className="panel commits"><div className="panel-title"><div><h3>Recent commits</h3><p>Latest commits returned by GitBranch</p></div><Clock3/></div>{data.recent_commits.slice(0,8).map(c=><div className="commit" key={c.sha}><code>{c.sha}</code><span>{c.message}</span><small>{c.author} · {date(c.date)}</small><a href={c.url} target="_blank"><ExternalLink size={14}/></a></div>)}</article>
   <p className="data-note">{data.data_note} · Repository language: {r.language||'Not specified'} · Default branch: {r.default_branch}</p>
  </section>}
  <footer><span>GitScope <i>·</i> Independent project</span><span>Built with React, FastAPI, GitBranch REST API & SQLite</span></footer>
 </main>
}
