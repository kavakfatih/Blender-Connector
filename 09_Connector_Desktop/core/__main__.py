"""Run a bounded self-test without external dependencies."""
import argparse
import json
from urllib.request import Request, build_opener, ProxyHandler
from .service import ConnectorService

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--self-test", action="store_true", required=True)
    parser.parse_args()
    with ConnectorService() as service:
        request = Request(service.endpoint + "/v1/health",
                          headers={"Authorization": "Bearer " + service.token})
        with build_opener(ProxyHandler({})).open(request, timeout=3) as response:
            data = json.load(response)
        if data["status"] != "ok":
            raise SystemExit(1)
        print(json.dumps(data))

if __name__ == "__main__":
    main()
