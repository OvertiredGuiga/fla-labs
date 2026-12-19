(async () => {
  "use strict";
  let W;
  const assigned = globalThis.FlaDataParts;
  const manifest = globalThis.FlaDataManifest;
  try {
    if(!manifest||manifest.codec!=="gzip+base64"||!Array.isArray(assigned)||
       assigned.length!==manifest.parts||manifest.parts>40||
       !Array.from({length:manifest.parts},(_,i)=>assigned[i]).every(s=>typeof s==="string"&&s.length<=196000&&s.length%4===0))
      throw new Error("missing snapshot");
    if(typeof DecompressionStream!=="function")throw new Error("no gzip support");
    const binary=atob(assigned.join(""));
    if(binary.length!==manifest.gzip_bytes)throw new Error("snapshot size");
    const compressed=Uint8Array.from(binary,c=>c.charCodeAt(0));
    const stream=new Blob([compressed]).stream().pipeThrough(new DecompressionStream("gzip"));
    const bytes=await new Response(stream).arrayBuffer();
    if(bytes.byteLength!==manifest.uncompressed_bytes)throw new Error("snapshot length");
    if(globalThis.crypto?.subtle){
      const hash=await crypto.subtle.digest("SHA-256",bytes);
      const hex=Array.from(new Uint8Array(hash),x=>x.toString(16).padStart(2,"0")).join("");
      if(hex!==manifest.json_sha256)throw new Error("snapshot integrity");
    }
    const candidate=JSON.parse(new TextDecoder("utf-8",{fatal:true}).decode(bytes));
    if(candidate?.metadata?.records!==manifest.records||candidate?.metadata?.git_blob!==manifest.git_blob)
      throw new Error("snapshot metadata");
    W=candidate;
  } catch (_) { W=null; }
  document.getElementById("loading").hidden=true;
  const $=id=>document.getElementById(id);
  if(!W||!W.groups||!Object.keys(W.groups).length){
    $("error").textContent="Could not load the snapshot. Keep the fladata folder together and use a browser with native gzip support. / Não foi possível abrir a base. Mantenha a pasta fladata completa e use um navegador com suporte nativo a gzip.";
    $("error").hidden=false;return;
  }
  const L={en:{open:"Core FlaLabs dashboard",sources:"Sources",language:"Language",offline:"Public snapshot",title:"Explore fladata.txt",intro:"The published fladata.txt snapshot is loaded as a separate dataset. No upload is needed. Original categories, line numbers, and values are preserved. This viewer does not assign a license to the data.",source:"Original TXT",category:"Record type",search:"Search values and related names",placeholder:"e.g. match, player or statistic",prev:"Previous",next:"Next",clear:"Clear filters",line:"Line",outOf:" of ",shown:" records in this type",all:"All",total:" source records",table:"Record table",explorer:"Record explorer",empty:"No records match the filters.",atleta_id:"Player",partida_id:"Match",partida_id_nucleo:"Match",competicao:"Competition",ano:"Season",campo_bruto:"Statistic",status:"Status",status_fonte:"Status"},
  "pt-BR":{open:"Painel principal do FlaLabs",sources:"Fontes",language:"Idioma",offline:"Base publicada",title:"Explore o fladata.txt",intro:"O snapshot publicado do fladata.txt abre como uma base separada. Não precisa fazer upload. As categorias, as linhas e os valores originais foram mantidos. A consulta não atribui licença aos dados.",source:"TXT original",category:"Tipo de registro",search:"Buscar valores e nomes associados",placeholder:"Ex.: partida, atleta ou estatística",prev:"Anterior",next:"Próxima",clear:"Limpar filtros",line:"Linha",outOf:" de ",shown:" registros neste tipo",all:"Todos",total:" registros na fonte",table:"Tabela de registros",explorer:"Consulta de registros",empty:"Nenhum registro corresponde aos filtros.",atleta_id:"Atleta",partida_id:"Partida",partida_id_nucleo:"Partida",competicao:"Competição",ano:"Temporada",campo_bruto:"Estatística",status:"Status",status_fonte:"Status"}};
  const kinds={en:{jogo:"Matches",jogador:"Players",painel_individual:"Player records",contexto_escalacao:"Lineup context",observacao_estreita_nao_painel:"Narrow non-panel observations",amostra_partida:"Match annex samples",catalogo:"Annex catalog",trecho_parcial:"Partial extract"},
  "pt-BR":{jogo:"Jogos",jogador:"Atletas",painel_individual:"Registros individuais",contexto_escalacao:"Contexto de escalação",observacao_estreita_nao_painel:"Observações estreitas fora do painel",amostra_partida:"Amostras de partidas do anexo",catalogo:"Catálogo do anexo",trecho_parcial:"Trecho parcial"}};
  const display=x=>x==null?"":typeof x==="object"?JSON.stringify(x):String(x);
  const fold=x=>display(x).normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();
  const match=new Map((W.groups.jogo?.rows||[]).map(([,r])=>[r.partida_id,r]));
  const athlete=new Map((W.groups.jogador?.rows||[]).map(([,r])=>[r.atleta_id,r.atleta]));
  const describeMatch=r=>r?[r.data_local,r.mandante,r.visitante,r.competicao].filter(Boolean).join(" · "):"";
  const values=(r,key)=>{
    if(Object.hasOwn(r,key))return display(r[key]);
    const m=match.get(r.partida_id||r.partida_id_nucleo);
    if(key==="competicao"||key==="ano")return display(m?.[key]);
    return "";
  };
  const labels=(r,k)=>k==="atleta_id"?athlete.get(r[k]):(k==="partida_id"||k==="partida_id_nucleo")?describeMatch(match.get(r[k])):"";
  let lang="en", fmt=new Intl.NumberFormat(lang), current, page=0, controls=[], rows=[], index=null, timer;
  function t(k){return L[lang][k]??k;}
  function el(name,txt){const node=document.createElement(name);node.textContent=txt??"";return node;}
  function option(value,label){const n=el("option",label);n.value=value;return n;}
  function render(){
    const size=50, start=page*size, end=Math.max(1,Math.ceil(rows.length/size));
    $("prev").disabled=page===0;$("next").disabled=page+1>=end;
    $("status").textContent=fmt.format(rows.length)+t("outOf")+fmt.format(current.rows.length)+t("shown");
    $("page").textContent=fmt.format(page+1)+" / "+fmt.format(end);
    const body=document.createDocumentFragment();
    if(!rows.length){const tr=el("tr"),td=el("td",t("empty"));td.colSpan=current.header.length+1;tr.append(td);body.append(tr);}
    for(const [number,item] of rows.slice(start,start+size)){
      const tr=el("tr");tr.append(el("td",number));
      for(const c of current.header){
        const td=el("td",display(item[c]));
        const label=labels(item,c);if(label)td.title=label;
        tr.append(td);
      }
      body.append(tr);
    }
    $("rows").replaceChildren(body);
  }
  function filter(){
    const words=fold($("search").value).trim().split(/\s+/).filter(Boolean), selected=controls.filter(([,s])=>s.value!=="");
    if(words.length&&!index)index=current.rows.map(([,r])=>fold([...Object.values(r).map(display),r.atleta,labels(r,"atleta_id"),labels(r,"partida_id"),labels(r,"partida_id_nucleo")].join(" ")));
    rows=current.rows.filter(([,r],i)=>selected.every(([key,s])=>values(r,key)===s.value)&&(!words.length||words.every(w=>index[i].includes(w))));page=0;render();
  }
  function show(kind, restored={}){
    current=W.groups[kind];index=null;controls=[];
    $("search").value=restored.search??"";
    const head=el("tr");for(const col of [t("line"),...current.header]){const th=el("th",col);th.scope="col";head.append(th);}$("head").replaceChildren(head);
    $("filters").replaceChildren();
    for(const key of ["atleta_id","partida_id","partida_id_nucleo","competicao","ano","campo_bruto","status","status_fonte"]){
      const data=new Map();for(const [,r] of current.rows){const v=values(r,key);if(v&&!data.has(v))data.set(v,labels(r,key)||v);}
      if(data.size<2||data.size>350)continue;
      const select=el("select"), label=el("label",t(key));select.append(option("",t("all")));
      for(const [v,shown] of [...data].sort((a,b)=>a[1].localeCompare(b[1],lang,{numeric:true})))select.append(option(v,shown));
      select.value=restored.filters?.[key]??"";select.addEventListener("change",filter);label.append(select);$("filters").append(label);controls.push([key,select]);
    }
    filter();
  }
  function locale(){
    lang=$("language").value==="pt-BR"?"pt-BR":"en";fmt=new Intl.NumberFormat(lang);document.documentElement.lang=lang;
    for(const node of document.querySelectorAll("[data-t]"))node.textContent=t(node.dataset.t);
    $("search").placeholder=t("placeholder");$("app").setAttribute("aria-label",t("explorer"));$("table-region").setAttribute("aria-label",t("table"));
    $("total").textContent=fmt.format(W.metadata.records)+t("total");
    const dropdown=$("type"),selected=dropdown.value||"painel_individual",restored={search:$("search").value,filters:Object.fromEntries(controls.map(([k,s])=>[k,s.value]))};
    dropdown.replaceChildren();
    for(const [key,group] of Object.entries(W.groups))dropdown.append(option(key,(kinds[lang][key]??key)+" · "+fmt.format(group.rows.length)));
    dropdown.value=selected;show(selected,restored);
  }
  $("type").addEventListener("change",()=>show($("type").value));
  $("search").addEventListener("input",()=>{clearTimeout(timer);timer=setTimeout(filter,180);});
  $("clear").addEventListener("click",()=>{$("search").value="";controls.forEach(([,s])=>s.value="");filter();});
  $("prev").addEventListener("click",()=>{if(page){page--;render();}});$("next").addEventListener("click",()=>{if((page+1)*50<rows.length){page++;render();}});
  $("language").addEventListener("change",locale);$("app").hidden=false;locale();
})();
