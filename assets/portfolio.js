(() => {
  const el = id => document.getElementById(id);
  const panel = el('kn'), slider = el('growth');
  let scenario = 'adverse', vi = new URLSearchParams(location.search).get('lang') === 'vi';
  const buttons = panel.querySelectorAll('[data-scenario]');
  function draw() {
    panel.lang = vi ? 'vi' : 'en';
    panel.querySelectorAll('a.project-link').forEach(link => {
      const url = new URL(link.href);
      url.searchParams.set('lang', panel.lang);
      link.href = url.href;
    });
    buttons.forEach(b => b.setAttribute('aria-pressed', b.dataset.scenario === scenario));
    const path = [12.91713,...window.capitalPaths[scenario][+slider.value]];
    const target = 11.5;
    const fmt = n => n.toFixed(2).replace('.',vi?',':'.')+'%';
    const first = path.findIndex(n=>n<target);
    el('rate').value = slider.value + '%';
    const msg = first < 0 ?
      (vi?'CAR đạt mục tiêu 11,50% trong cả ba năm.':'CAR meets the 11.50% target in all three years.') :
      (vi?'CAR xuống dưới mục tiêu lần đầu vào năm '+first+' ('+fmt(path[first])+').':'CAR first falls below target in year '+first+' ('+fmt(path[first])+').');
    el('insight').textContent = msg;
    const low = Math.min(...path,target), high = Math.max(...path,target);
    const y = n => 119 - (n-low)/(high-low)*85;
    const x = i => 35 + i*122;
    const pts = path.map((n,i)=>x(i)+','+y(n)).join(' ');
    const chart=el('plot');
    chart.setAttribute('aria-label','CAR · '+path.map(fmt).join(', '));
    chart.innerHTML = `<defs><linearGradient id="capital-fill" x2="0" y2="1"><stop stop-color="#b9ed9d" stop-opacity=".28"/><stop offset="1" stop-color="#b9ed9d" stop-opacity="0"/></linearGradient></defs>
    <g stroke="#ffffff25">${[34,76,119,144].map(a=>'<path d="M5 '+a+'H435"/>').join('')}</g>
    <polygon points="35,144 ${pts} 401,144" fill="url(#capital-fill)"/>
    <path d="M5 ${y(target)}H435" stroke="#f9c488" stroke-width="1.5" stroke-dasharray="5 5"/>
    <polyline fill="none" stroke="#d6f69b" stroke-width="3" points="${pts}"/>
    ${path.map((n,i)=>`<circle cx="${x(i)}" cy="${y(n)}" r="5" fill="#d6f69b" stroke="#103d35" stroke-width="2"/>
    <text x="${x(i)}" y="${y(n)+(n<target && y(n)-y(target)<25?21:-12)}" fill="white" font-weight="bold" text-anchor="middle">${fmt(n)}</text>
    <text x="${x(i)}" y="166" fill="#c1d8cf" text-anchor="middle">${i?(vi?'Năm ':'Year ')+i:(vi?'Ban đầu':'Start')}</text>`).join('')}`;
    el('target-key').textContent = (vi?'Mục tiêu nội bộ ':'Internal target ')+fmt(target);
  }
  el('plot').insertAdjacentHTML('afterend','<div id="target-key"></div>');
  buttons.forEach(b=>b.onclick=()=>{scenario=b.dataset.scenario;draw()});
  slider.oninput=draw;
  el('language').onclick=()=>{vi=!vi;draw();const url=new URL(location.href);url.searchParams.set('lang',panel.lang);history.replaceState(null,'',url)};
  draw();
})();
