"""Launch a trusted local portable Studio bundle; Python 3.12+ required."""
import argparse
import os
from pathlib import Path
import secrets
import sys
import webbrowser
from studio_bridge import make_server
from db_audit import InvalidSource

def main():
    root=Path(__file__).resolve().parents[1]
    name='farsiintegrity.exe' if os.name=='nt' else 'farsiintegrity'
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port',type=int,default=0,help='Loopback port, 0 selects an available port')
    parser.add_argument('--no-browser',action='store_true')
    parser.add_argument('--profile',action='append',type=Path,default=[])
    args=parser.parse_args()
    binary=root/name
    if not binary.is_file():
        binary=root/'target'/'release'/name
    dist=root/'studio'/'dist'
    # New independent session per launch; never pass the token in a URL.
    token=secrets.token_urlsafe(32)
    try:
        with make_server(args.port,binary,dist,token,args.profile) as server:
            url=f'http://127.0.0.1:{server.server_port}'
            print('Studio: '+url,flush=True)
            print('Studio session token (keep private): '+token,flush=True)
            if not args.no_browser:
                try:
                    webbrowser.open(url,new=2)
                except (OSError,webbrowser.Error):
                    print('Open the displayed loopback address manually.',file=sys.stderr)
            server.serve_forever()
    except KeyboardInterrupt:
        return 0
    except (OSError,ValueError,TypeError,InvalidSource):
        print('Portable Studio startup rejected; check the extracted bundle and profiles.',file=sys.stderr)
        return 2
    return 0

if __name__=='__main__':sys.exit(main())
