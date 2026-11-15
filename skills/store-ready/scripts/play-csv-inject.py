"""Play Console › Data safety › Import from CSV, when an agent's browser tool can't use the file picker.

usage: python3 play-csv-inject.py <data-safety.csv> <out.js>
Writes a small page script that puts the CSV into the dialog's file input and fires `change`. Open the
Import from CSV dialog, then run out.js in the page (DevTools console, or your browser tool's "evaluate JS").
Then click Import and confirm the second "Import from CSV?" popup once.
"""
import base64, sys, pathlib
csv_path, out = sys.argv[1], sys.argv[2]
b64 = base64.b64encode(pathlib.Path(csv_path).read_bytes()).decode()
name = pathlib.Path(csv_path).name
js = ("(()=>{const i=document.querySelector('input[type=file]');if(!i)return 'no input';"
      f"const bin=atob('{b64}');const u=new Uint8Array(bin.length);for(let k=0;k<bin.length;k++)u[k]=bin.charCodeAt(k);"
      f"const f=new File([u],'{name}',{{type:'text/csv'}});const dt=new DataTransfer();dt.items.add(f);i.files=dt.files;"
      "i.dispatchEvent(new Event('input',{bubbles:true}));i.dispatchEvent(new Event('change',{bubbles:true}));"
      "return 'set '+i.files.length+' '+i.files[0].name+' '+i.files[0].size})()")
pathlib.Path(out).write_text(js)
print(f'wrote {out} ({len(js)} chars)')
