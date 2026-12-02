"""Run an offline check and expose a concise failure as a CI annotation."""
from pathlib import Path
import runpy,sys,traceback
try:
 script=Path(sys.argv[1]).resolve()
 if script.parent!=Path(__file__).resolve().parent or not script.name.startswith('check-registration-'):
  raise ValueError('Expected a registration check in tools/')
 runpy.run_path(str(script),run_name='__main__')
except Exception as error:
 frames=traceback.extract_tb(error.__traceback__)
 frame=frames[-1] if frames else None
 location=f'{Path(frame.filename).name}:{frame.lineno}: {frame.line}' if frame else 'unknown location'
 message=f'{type(error).__name__}: {error} — {location}'
 message=message.replace('%','%25').replace('\r','%0D').replace('\n','%0A')
 print(f'::error title=Registration browser check::{message}',flush=True)
 raise
