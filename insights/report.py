"""HTML-отчёт: одна страница, все данные внутри, без интернета."""
import json

TEMPLATE = r"""<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Мои траты — разбор</title>
<style>
 :root{--bg:#0f1218;--p:#161b23;--p2:#1d232d;--l:#2a313c;--t:#e9e7e2;--d:#8d939c;--a:#f0a33a;--b:#7aa2d6;--g:#7fb069;--r:#e0675a;--v:#a98bd6}
 *{box-sizing:border-box;margin:0;padding:0}
 body{background:var(--bg);color:var(--t);font:16px/1.5 -apple-system,system-ui,"Segoe UI",Roboto,sans-serif;padding:40px 20px 80px}
 .wrap{max-width:1080px;margin:0 auto}
 h1{font-size:34px;letter-spacing:-.02em} h2{font-size:22px;margin-bottom:4px;letter-spacing:-.01em}
 .sub{color:var(--d)} .note{color:var(--d);font-size:13.5px;margin-top:10px}
 .demo{background:#3a2a10;color:var(--a);border:1px solid #6b4a17;border-radius:10px;padding:10px 14px;margin:16px 0}
 .kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:24px 0 8px}
 .kpi{background:var(--p);border:1px solid var(--l);border-radius:14px;padding:16px}
 .kpi b{display:block;font-size:26px;letter-spacing:-.02em} .kpi span{color:var(--d);font-size:13px}
 section{background:var(--p);border:1px solid var(--l);border-radius:16px;padding:22px;margin-top:18px}
 .grid2{display:grid;grid-template-columns:1fr 1fr;gap:18px}
 table{width:100%;border-collapse:collapse;margin-top:12px;font-size:14.5px}
 td,th{padding:7px 8px;border-bottom:1px solid var(--l);text-align:left;vertical-align:top} th{color:var(--d);font-weight:500;font-size:13px}
 td.n,th.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
 .up{color:var(--r)} .down{color:var(--g)} .muted{color:var(--d)}
 svg{display:block;width:100%;height:auto;overflow:visible} svg text{font:12px -apple-system,system-ui,sans-serif;fill:var(--d)}
 .pill{display:inline-block;background:var(--p2);border:1px solid var(--l);border-radius:999px;padding:2px 10px;font-size:13px;margin:4px 6px 0 0}
 .mcin{display:flex;gap:12px;flex-wrap:wrap;margin-top:14px;align-items:end}
 .mcin label{font-size:13px;color:var(--d);display:flex;flex-direction:column;gap:4px}
 .mcin input{background:#0b0e13;color:var(--t);border:1px solid var(--l);border-radius:8px;padding:8px 10px;font:inherit;width:170px}
 .mcout{font-size:17px;margin-top:12px} .mcout b{color:var(--a)}
 .bar{height:8px;background:var(--l);border-radius:5px;overflow:hidden;position:relative} .bar i{position:absolute;left:0;top:0;bottom:0;border-radius:5px}
 .bar u{position:absolute;top:-3px;bottom:-3px;width:2px;background:var(--t)}
 footer{color:var(--d);font-size:13px;margin-top:30px;text-align:center}
 @media(max-width:800px){.kpis{grid-template-columns:1fr 1fr}.grid2{grid-template-columns:1fr}}
</style></head><body><div class="wrap">
<h1>Мои траты — разбор</h1>
<div class="sub" id="period"></div>
<div id="demo"></div>
<div class="kpis" id="kpis"></div>
<div id="main"></div>
<footer>Отчёт собран на твоём компьютере, данные никуда не отправлялись.</footer>
</div>
<script>
const D=__DATA__;
const $=s=>document.querySelector(s);
const f=v=>v==null?'—':Math.round(v).toLocaleString('ru-RU');
const k=v=>Math.abs(v)>=1e6?(v/1e6).toFixed(1).replace('.',',')+' млн':Math.abs(v)>=1e4?Math.round(v/1e3)+' тыс':f(v);
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const PAL=['#f0a33a','#7aa2d6','#7fb069','#a98bd6','#e0675a','#5fbfb0','#d9b26f','#8d939c'];
let H='';
const sec=(title,sub,body,note)=>`<section><h2>${title}</h2>${sub?`<div class="sub">${sub}</div>`:''}${body}${note?`<div class="note">${note}</div>`:''}</section>`;

// ---------- простые графики на SVG
function vbars(labels,vals,{w=520,h=200,color='#7aa2d6',hl=-1,fmt=k,vl=true}={}){const mx=Math.max(...vals,1),bw=w/vals.length;
  return`<svg viewBox="0 0 ${w} ${h+40}">`+vals.map((v,i)=>{const bh=v/mx*h,x=i*bw+bw*.15;
    return`<rect x="${x}" y="${h-bh+14}" width="${bw*.7}" height="${bh}" rx="4" fill="${i===hl?'#f0a33a':color}"/>
      ${vl?`<text x="${x+bw*.35}" y="${h-bh+8}" text-anchor="middle">${fmt(v)}</text>`:''}<text x="${x+bw*.35}" y="${h+32}" text-anchor="middle">${labels[i]}</text>`}).join('')+`</svg>`}
function stack(months,series,{w=1000,h=220}={}){const keys=Object.keys(series),n=months.length,tot=months.map((_,i)=>keys.reduce((a,c)=>a+series[c][i],0)),mx=Math.max(...tot,1),bw=w/n;
  let s=`<svg viewBox="0 0 ${w} ${h+60}">`;
  months.forEach((m,i)=>{let y=h+10;keys.forEach((c,j)=>{const bh=series[c][i]/mx*h;y-=bh;s+=`<rect x="${i*bw+bw*.12}" y="${y}" width="${bw*.76}" height="${Math.max(bh,0)}" fill="${PAL[j%PAL.length]}"/>`});
    s+=`<text x="${i*bw+bw/2}" y="${h+28}" text-anchor="middle">${m.slice(5)}.${m.slice(2,4)}</text><text x="${i*bw+bw/2}" y="${h+10-tot[i]/mx*h-6}" text-anchor="middle">${k(tot[i])}</text>`});
  s+='</svg><div>'+keys.map((c,j)=>`<span class="pill"><span style="color:${PAL[j%PAL.length]}">■</span> ${esc(c)}</span>`).join('')+'</div>';return s}
function heat(m,{w=1000}={}){const mx=Math.max(...m.flat(),1),cw=(w-40)/24,ch=24;
  let s=`<svg viewBox="0 0 ${w} ${7*ch+30}">`;
  m.forEach((row,r)=>{s+=`<text x="0" y="${r*ch+16}">${D.wd[r]}</text>`;row.forEach((v,c)=>{const a=v/mx;
    s+=`<rect x="${40+c*cw}" y="${r*ch}" width="${cw-2}" height="${ch-2}" rx="3" fill="${v?`rgba(240,163,58,${.12+a*.88})`:'#1d232d'}"><title>${D.wd[r]} ${c}:00 — ${v} покупок</title></rect>`})});
  for(let c=0;c<24;c+=3)s+=`<text x="${40+c*cw}" y="${7*ch+18}">${c}:00</text>`;return s+'</svg>'}

// ---------- шапка
const O=D.overview;
$('#period').textContent=`по выпискам с ${O.from} по ${O.to} · ${f(O.days)} дней · ${f(O.ops)} операций`;
if(D.demo)$('#demo').innerHTML='<div class="demo">Это демо на выдуманных данных. Положи свои выписки Т-Банка в папку «выписки» и запусти программу ещё раз.</div>';
$('#kpis').innerHTML=[[k(O.spent)+' ₽','потрачено за период'],[f(O.per_day)+' ₽','в среднем в день'],[k(O.per_month)+' ₽','в среднем в месяц'],[f(O.purchases),'покупок картой']]
  .map(([a,b])=>`<div class="kpi"><b>${a}</b><span>${b}</span></div>`).join('');

// ---------- куда уходят деньги
const C=D.categories;
H+=sec('Куда уходят деньги','Средние траты в месяц по категориям и как менялся каждый месяц',
  `<div class="grid2"><table><tr><th>Категория</th><th class="n">в месяц</th><th class="n">доля</th></tr>`+
  C.rows.slice(0,12).map(r=>`<tr><td>${esc(r.category)}</td><td class="n">${f(r.per_month)} ₽</td><td class="n muted">${String(r.share).replace('.',',')}%</td></tr>`).join('')+
  `</table><div>${stack(C.months,C.stack,{w:560,h:230})}</div></div>`,
  'Переводы между своими счетами и в копилку не считаются тратами. Категории задаются в файле «категории.txt» — его можно дописать.');

// ---------- ритм
const R=D.rhythm,mxwd=R.by_weekday.indexOf(Math.max(...R.by_weekday));
H+=sec('Ритм недели',`В среднем в день уходит ${f(R.avg)} ₽. Самый дорогой день — ${['понедельник','вторник','среда','четверг','пятница','суббота','воскресенье'][mxwd]}.`,
  `<div class="grid2"><div>${vbars(D.wd,R.by_weekday,{hl:mxwd})}</div><div>${vbars(Array.from({length:31},(_,i)=>i%5===0?String(i+1):''),R.by_dom,{color:'#5fbfb0',vl:false})}<div class="note" style="text-align:center">по числам месяца</div></div></div>
   <h2 style="margin-top:22px;font-size:17px">Когда ты покупаешь</h2><div class="sub" style="font-size:14px">Чем ярче клетка, тем чаще в этот час ты что-то покупаешь картой</div>${heat(R.heat)}`);

// ---------- какие дни дороже
const DY=D.days;
if(DY.rows.length)H+=sec('Какие дни дороже',`Обычный день — около ${f(DY.base)} ₽. Здесь только то, что почти точно не случайность.`,
  `<table>${DY.rows.map(r=>`<tr><td>${esc(r.label)[0].toUpperCase()+esc(r.label).slice(1)}</td><td class="n">≈ ${f(r.avg)} ₽</td><td class="n ${r.pct>0?'up':'down'}">${r.pct>0?'+':''}${r.pct}%</td></tr>`).join('')}</table>`,
  'Как проверяли: дни с признаком сравнивали с остальными и 2000 раз перемешивали дни случайно. Если случайное перемешивание даёт такую же разницу чаще, чем в 5% случаев, признак не показываем.');

// ---------- привычки
const HB=D.habits;
if(HB.length)H+=sec('Привычки','Места, куда ты ходишь регулярно (последние полгода)',
  `<table><tr><th>Где</th><th class="n">раз в месяц</th><th class="n">обычно раз в</th><th class="n">чек</th><th class="n">в месяц</th><th>когда</th></tr>`+
  HB.map(r=>`<tr><td>${esc(r.merchant)}<div class="muted" style="font-size:12.5px">${esc(r.category)}</div></td><td class="n">${String(r.per_month).replace('.',',')}</td><td class="n">${r.every_days?String(r.every_days).replace('.',',')+' дн.':'—'}</td><td class="n">${f(r.check)} ₽</td><td class="n">${f(r.month_sum)} ₽</td><td class="muted">чаще ${r.weekday}, около ${r.hour}:00</td></tr>`).join('')+`</table>`);

// ---------- подписки
const SB=D.subscriptions;
if(SB.length)H+=sec('Подписки и регулярные списания',`Одна и та же сумма с одной и той же периодичностью. Всего ≈ ${f(SB.reduce((a,r)=>a+r.per_month,0))} ₽ в месяц.`,
  `<table><tr><th>Что</th><th class="n">сумма</th><th>как часто</th><th class="n">следующее</th></tr>`+SB.map(r=>`<tr><td>${esc(r.merchant)}<div class="muted" style="font-size:12.5px">с ${r.since}</div></td><td class="n">${f(r.amount)} ₽</td><td>${r.period}</td><td class="n">~${r.next}</td></tr>`).join('')+`</table>`);

// ---------- завтра
const T=D.tomorrow;
if(T.rows.length)H+=sec(`Что ты, скорее всего, купишь ${T.date} (${T.weekday})`,`По привычкам в этот день уйдёт около ${f(T.expected)} ₽`,
  `<table>${T.rows.map(r=>`<tr><td>${esc(r.merchant)}</td><td style="width:45%"><div class="bar"><i style="width:${r.p}%;background:var(--a)"></i></div></td><td class="n">${r.p}%</td><td class="n muted">≈ ${f(r.bill)} ₽</td></tr>`).join('')}</table>`,
  'Шанс складывается из двух вещей: как часто ты возвращаешься туда после такой же паузы, как сейчас, и как часто бываешь там в этот день недели.');

// ---------- темп месяца
const P=D.pace;
if(P.rows.length)H+=sec(`Темп этого месяца (${P.month})`,`Сколько потрачено к ${P.day}-му числу по сравнению с тем, сколько обычно уходит к этому же числу (среднее за ${P.months_base} мес.)`,
  `<table><tr><th>Категория</th><th class="n">сейчас</th><th class="n">обычно к ${P.day}-му</th><th style="width:30%"></th><th class="n">темп</th></tr>`+
  P.rows.map(r=>{const mx=Math.max(r.now,r.usual,r.month_usual,1),c=r.ratio==null?'muted':r.ratio>1.15?'up':r.ratio<.85?'down':'muted';
    return`<tr><td>${esc(r.category)}</td><td class="n">${f(r.now)} ₽</td><td class="n muted">${f(r.usual)} ₽</td>
     <td><div class="bar"><i style="width:${r.now/mx*100}%;background:${c==='up'?'var(--r)':c==='down'?'var(--g)':'var(--b)'}"></i><u style="left:${r.usual/mx*100}%"></u></div></td>
     <td class="n ${c}">${r.ratio==null?'новое':r.ratio>1.15?'быстрее ×'+String(r.ratio).replace('.',','):r.ratio<.85?'медленнее':'как обычно'}</td></tr>`}).join('')+`</table>`,
  'Белая черта — где ты обычно находишься к этому числу.');

// ---------- Монте-Карло
const M=D.montecarlo;
{const w=1000,h=300,n=M.days,mx=Math.max(...M.p90,...M.paths.flat())*1.05,X=i=>40+i/(n)*(w-60),Y=v=>h-v/mx*h+10;
  const band=(a,b,op)=>`<path d="M${a.map((v,i)=>`${X(i+1)},${Y(v)}`).join('L')}L${b.map((v,i)=>`${X(i+1)},${Y(v)}`).reverse().join('L')}Z" fill="rgba(122,162,214,${op})"/>`;
  let s=`<svg viewBox="0 0 ${w} ${h+40}">`;
  for(let g=0;g<=4;g++){const v=mx*g/4;s+=`<line x1="40" x2="${w-20}" y1="${Y(v)}" y2="${Y(v)}" stroke="#2a313c"/><text x="0" y="${Y(v)+4}">${k(v)}</text>`}
  M.paths.forEach(p=>s+=`<polyline points="${p.map((v,i)=>`${X(i+1)},${Y(v)}`).join(' ')}" fill="none" stroke="rgba(122,162,214,.13)"/>`);
  s+=band(M.p10,M.p90,.16)+band(M.p25,M.p75,.22)+`<polyline points="${M.p50.map((v,i)=>`${X(i+1)},${Y(v)}`).join(' ')}" fill="none" stroke="#e9e7e2" stroke-width="2.5"/>`;
  for(let i=0;i<n;i+=5)s+=`<text x="${X(i+1)}" y="${h+32}" text-anchor="middle">+${i+1} дн.</text>`;
  s+=`<text x="${X(n)}" y="${Y(M.p50[n-1])-8}" text-anchor="end" style="fill:#e9e7e2">скорее всего ${k(M.p50[n-1])}</text></svg>`;
  H+=sec('Сколько уйдёт за следующие 30 дней',`Скорее всего ${f(M.p50[n-1])} ₽, почти точно от ${f(M.p10[n-1])} до ${f(M.p90[n-1])} ₽`,
   s+`<div class="mcin"><label>Сейчас на счетах, ₽<input id="mcB" type="number" placeholder="например 60000"></label>
     <label>Придёт за эти 30 дней, ₽<input id="mcI" type="number" placeholder="например 90000"></label></div><div class="mcout" id="mcout">Впиши, сколько у тебя денег и сколько придёт, — посчитаю, хватит ли.</div>`,
   'Как это считается (метод Монте-Карло): берём твои настоящие траты за последние 90 дней, режем на кусочки по неделе и в случайном порядке склеиваем из них следующий месяц. Неделями — чтобы пятница оставалась пятницей, а не смешивалась со вторником. Так делаем 20 000 раз и смотрим, как часто выходит та или иная сумма. Тонкие линии — несколько таких вариантов, светлая полоса — 8 из 10 вариантов, белая линия — середина.');}

// ---------- смена режима
const CP=D.changepoints;
if(CP.rows.length)H+=sec('Где поменялись привычки','Категории, где траты в какой-то момент заметно сдвинулись и так и остались',
  CP.rows.map(r=>{const w=1000,h=90,mx=Math.max(...r.series,1),bw=w/r.series.length;
    return`<div style="margin-top:14px"><b>${esc(r.category)}</b> <span class="${r.after>r.before?'up':'down'}">с ${r.since}: ${k(r.before)} → ${k(r.after)} ₽ в месяц</span>
     <svg viewBox="0 0 ${w} ${h+6}">${r.series.map((v,i)=>`<rect x="${i*bw+1}" y="${h-v/mx*h}" width="${bw-2}" height="${v/mx*h}" rx="2" fill="${i>=r.k?(r.after>r.before?'#e0675a':'#7fb069'):'#3a4352'}"/>`).join('')}</svg></div>`}).join(''),
  'Каждый столбик — неделя. Ищем такую неделю, до и после которой средние траты отличаются сильнее всего, и показываем, только если разница слишком большая для случайности.');

// ---------- инфляция
const IN=D.inflation;
if(IN.rows.length)H+=sec('Личная инфляция',`Средний чек в одних и тех же местах сейчас и полгода назад${IN.index!=null?`. В целом: <b class="${IN.index>0?'up':'down'}">${IN.index>0?'+':''}${String(IN.index).replace('.',',')}%</b>`:''}`,
  `<table><tr><th>Где</th><th class="n">полгода назад</th><th class="n">сейчас</th><th class="n"></th></tr>`+IN.rows.map(r=>`<tr><td>${esc(r.merchant)}</td><td class="n muted">${f(r.old)} ₽</td><td class="n">${f(r.new)} ₽</td><td class="n ${r.pct>0?'up':r.pct<0?'down':'muted'}">${r.pct>0?'+':''}${r.pct}%</td></tr>`).join('')+`</table>`,
  'Это не официальная инфляция, а твоя: сравниваем медианный чек в каждом месте за последние 3 месяца и за такие же 3 месяца полгода назад.');

// ---------- крупные
const TL=D.tail;
if(TL.rows&&TL.rows.length)H+=sec('Крупные покупки',`За 3 месяца ${f(TL.n10)} самых крупных покупок из ${f(TL.n)} — это ${TL.share}% всех трат`,
  `<table>${TL.rows.map(r=>`<tr><td>${esc(r.what)}</td><td class="muted">${r.date}</td><td class="n">${f(r.amount)} ₽</td></tr>`).join('')}</table>`);

// ---------- прочее
if(D.other.length)H+=sec('Что попало в «прочее»','Если тут что-то знакомое — допиши кусок названия в файл «категории.txt» и запусти ещё раз',
  `<table>${D.other.map(r=>`<tr><td style="font-family:ui-monospace,monospace;font-size:13px">${esc(r.description)}</td><td class="n muted">${r.count} раз</td><td class="n">${f(r.sum)} ₽</td></tr>`).join('')}</table>`);

$('#main').innerHTML=H;
// ---------- «хватит ли»: считаем по тем же 20 000 вариантам
function mc(){const B=+$('#mcB').value||0,I=+$('#mcI').value||0;if(!B&&!I)return;
  const s=M.end_sample,have=B+I,neg=s.filter(v=>v>have).length/s.length,p80=s[Math.floor(s.length*.8)],p50=s[Math.floor(s.length*.5)];
  $('#mcout').innerHTML=`Через 30 дней останется скорее всего <b>${f(have-p50)} ₽</b>, а в 4 случаях из 5 — не меньше <b>${f(have-p80)} ₽</b>. `+
   (neg>0.005?`Шанс уйти в минус — <b>${Math.round(neg*100)}%</b>.`:'В минус почти точно не уйдёшь.')}
document.addEventListener('input',e=>{if(e.target.id==='mcB'||e.target.id==='mcI')mc()});
</script></body></html>"""


def render(data, path):
    html = TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/"))
    path.write_text(html, encoding="utf-8")
    return path
