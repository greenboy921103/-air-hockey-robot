"""SeSAC air hockey launcher. No access to the parent repository required."""
import os
from pathlib import Path
import sys

def launch():
    root=Path(__file__).resolve().parent
    os.chdir(root)
    sys.path.insert(0,str(root/'src'))
    if sys.argv[1:]==['--auto']:
        os.environ.setdefault('SDL_VIDEODRIVER','dummy')
        os.environ.setdefault('SDL_RENDER_DRIVER','software')
        import json
        from tempfile import mkdtemp
        sys.path.insert(0,str(root/'scripts'))
        from replay import worker
        Path('runs').mkdir(exist_ok=True)
        folder=Path(mkdtemp(prefix='auto-',dir='runs'))
        result=worker((0,'round','A','adaptive','standard',folder,True))
        summary=json.dumps(result,ensure_ascii=False,indent=2)
        (folder/'summary.json').write_text(summary,encoding='utf8')
        print(folder,summary)
        return int(result['state']!='END' or any(result[k] for k in ('manual','hold','warnings','walls')))
    from airhockey.run import main
    main()
    return 0

if __name__=='__main__':
    raise SystemExit(launch())
