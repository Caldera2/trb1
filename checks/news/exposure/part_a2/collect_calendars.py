"""Fetch named official schedule sources only; no trading/terminal modules."""
import concurrent.futures
import json

from fetch_source import fetch

REQUESTS = {
    "boe_mpc": "https://www.bankofengland.co.uk/monetary-policy/upcoming-mpc-dates",
    "boe_decision_time": "https://www.bankofengland.co.uk/monetary-policy/the-interest-rate-bank-rate",
    "boj_mpm": "https://www.boj.or.jp/en/mopo/mpmsche_minu/",
    "boj_schedule_pdf": "https://www.boj.or.jp/en/mopo/mpmsche_minu/m_ref/mref250731a.pdf",
    "jp_general_times": "https://www.stat.go.jp/data/guide/3.html",
    "jp_labour": "https://www.stat.go.jp/english/data/roudou/1543.html",
    "jp_labour_pdf": "https://www.stat.go.jp/data/roudou/pdf/kohyo26.pdf",
    "jp_cpi": "https://www.stat.go.jp/english/data/cpi/1582.html",
    "jp_family": "https://www.stat.go.jp/english/data/kakei/1562.htm",
    "jp_savings": "https://www.stat.go.jp/english/data/sav/2.html",
    "jp_household": "https://www.stat.go.jp/english/data/joukyou/13.html",
    "jp_retail": "https://www.stat.go.jp/english/data/kouri/doukou/15i6.htm",
    "jp_population": "https://www.stat.go.jp/english/data/jinsui/3.html",
    "jp_annual_business": "https://www.stat.go.jp/english/data/kkj/schedule.html",
    "jp_migration_index": "https://www.stat.go.jp/english/data/idou/index.html",
    "jp_services_index": "https://www.stat.go.jp/english/data/mbss/index.html",
    "jp_consumption_index": "https://www.stat.go.jp/english/data/cti/index.html",
    "ecb_weekly": "https://www.ecb.europa.eu/press/calendars/weekly/html/index.en.html",
    "ecb_decisions": "https://www.ecb.europa.eu/press/govcdec/mopo/html/index.en.html",
    "ecb_conference_july": "https://www.ecb.europa.eu/press/press_conference/html/index.en.html?date=2026-07-23",
    "ecb_conference_september": "https://www.ecb.europa.eu/press/press_conference/html/index.en.html?date=2026-09-10",
    "ecb_statistics_calendar": "https://www.ecb.europa.eu/stats/ecb_statistics/calendar/html/index.en.html",
    "destatis_historical_search": "https://www.destatis.de/SiteGlobals/Forms/Suche/Termine/EN/Terminsuche_Formular.html?templateQueryString=2026.07.30",
}


def main():
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        jobs = {pool.submit(fetch, name, url): name for name, url in REQUESTS.items()}
        for job in concurrent.futures.as_completed(jobs):
            metadata = job.result()
            print(json.dumps({"name": jobs[job], "status": metadata["status"], "bytes": metadata.get("bytes"), "snapshot": metadata["snapshot"]}), flush=True)


if __name__ == "__main__":
    main()
