// Büyük dosyalar (video, ses, HDR, yazı tipi) tarayıcının IndexedDB deposunda durur
let d;const open=()=>d??=new Promise((ok,no)=>{const r=indexedDB.open('blendy',1);r.onupgradeneeded=()=>r.result.createObjectStore('f');r.onsuccess=()=>ok(r.result);r.onerror=()=>no(r.error)});
const run=async(m,fn)=>{const db=await open();return new Promise((ok,no)=>{const t=db.transaction('f',m),r=fn(t.objectStore('f'));t.oncomplete=()=>ok(r.result);t.onerror=t.onabort=()=>no(t.error||r.error)})};
export const put=(k,v)=>run('readwrite',s=>s.put(v,k)),get=k=>run('readonly',s=>s.get(k)),del=k=>run('readwrite',s=>s.delete(k)),keys=()=>run('readonly',s=>s.getAllKeys());
