const themeSystem=matchMedia('(prefers-color-scheme:dark)');
const languageSelect=$('language');
languageSelect.replaceChildren(new Option('◎','system'),...Object.entries(catalog).map(([k,v])=>new Option(v.label,k)));
function chooseLanguage(code){
 const key=code==='system'?navigator.language.toLowerCase().split('-')[0]:code;
 return Object.hasOwn(catalog,key)?key:'ar'
}
function refreshLanguage(){
 lang=chooseLanguage(languageSelect.value);
 translateTools();stamp=shownDate='';tick();compare();
 if(comparing||$('msg').textContent)calculate(!!$('msg').textContent);
 durationResult();if(!$("people").hidden)renderPeople();document.dispatchEvent(new Event('translated'))
}
languageSelect.value=prefs('language','ar');if(!languageSelect.value)languageSelect.value='ar';
languageSelect.onchange=()=>{refreshLanguage();remember('language',languageSelect.value)};
window.addEventListener('languagechange',()=>{if(languageSelect.value==='system')refreshLanguage()});
function applyTheme(){
 const theme=prefs('theme','system');
 dark(theme==='system'?themeSystem.matches:theme==='dark');
 document.dispatchEvent(new Event('appearance'))
}
$('theme').onclick=()=>{const enabled=!document.documentElement.classList.contains('dark');remember('theme',enabled?'dark':'light');dark(enabled);document.dispatchEvent(new Event('appearance'))};
themeSystem.addEventListener('change',applyTheme);
copy=catalog.ar;if(!androidBook)loadPeople();refreshLanguage();applyTheme();
if(androidBook)for(const id of ['peopleTab','theme','language','paletteOpen'])$(id).disabled=true;
$('warning').hidden=true;
