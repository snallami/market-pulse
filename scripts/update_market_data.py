#!/usr/bin/env python3
"""Archive daily U.S. Treasury and ECB reference rates."""
from __future__ import annotations

from datetime import datetime
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import sys
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
TREASURY_URL = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value={}"
ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist-90d.xml"
TENORS = [("3-Month Treasury", "BC_3MONTH"), ("5-Year Treasury", "BC_5YEAR"), ("10-Year Treasury", "BC_10YEAR"), ("30-Year Treasury", "BC_30YEAR")]


def fetch(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": "MarketPulse/1.0 (+https://github.com/snallami/market-pulse)"})
    with urlopen(request, timeout=30) as response:
        return response.read()


def local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def parse_treasury(xml: bytes) -> list[tuple[str, dict[str, Decimal]]]:
    root = ET.fromstring(xml)
    output = []
    for entry in root.iter():
        if local(entry.tag) != "entry":
            continue
        values = {local(el.tag): (el.text or "").strip() for el in entry.iter()}
        date = values.get("NEW_DATE", "")[:10]
        if not date:
            continue
        try:
            rates = {name: Decimal(values[field]) for name, field in TENORS}
        except (KeyError, InvalidOperation):
            continue
        output.append((date, rates))
    return sorted(output, key=lambda item: item[0], reverse=True)


def parse_ecb(xml: bytes) -> list[tuple[str, dict[str, Decimal]]]:
    root = ET.fromstring(xml)
    output = []
    for cube in root.iter():
        date = cube.attrib.get("time")
        if not date:
            continue
        rates = {child.attrib.get("currency"): Decimal(child.attrib["rate"]) for child in cube if child.attrib.get("currency") in {"USD", "JPY", "GBP"} and "rate" in child.attrib}
        if len(rates) == 3:
            output.append((date, {
                "EUR/USD": rates["USD"],
                "USD/JPY": rates["JPY"] / rates["USD"],
                "GBP/USD": rates["USD"] / rates["GBP"],
            }))
    return sorted(output, key=lambda item: item[0], reverse=True)


def display_row(name: str, current: Decimal, previous: Decimal, places: int, url: str) -> dict[str, str]:
    unit = Decimal(1).scaleb(-places)
    difference = current - previous
    percent = difference / previous * 100
    return {
        "name": name,
        "last": f"{current.quantize(unit):,.{places}f}",
        "change": f"{difference:+,.{places}f}",
        "change_percent": f"{percent:+.2f}%",
        "url": url,
    }


def main() -> int:
    try:
        now = datetime.now(ZoneInfo("America/New_York"))
        treasury = parse_treasury(fetch(TREASURY_URL.format(now.year)))
        if len(treasury) < 2:
            treasury = sorted(treasury + parse_treasury(fetch(TREASURY_URL.format(now.year - 1))), key=lambda item: item[0], reverse=True)
        ecb = parse_ecb(fetch(ECB_URL))
        if len(treasury) < 2 or len(ecb) < 2:
            raise ValueError("Both sources need at least two dated observations")
        bond_rows = [display_row(name, treasury[0][1][name], treasury[1][1][name], 3, "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/TextView?type=daily_treasury_yield_curve") for name, _ in TENORS]
        fx_rows = [display_row(name, ecb[0][1][name], ecb[1][1][name], 4 if name != "USD/JPY" else 2, "https://data.ecb.europa.eu/data/datasets/EXR") for name in ("EUR/USD", "USD/JPY", "GBP/USD")]
        payload = {
            "retrieved_at": now.isoformat(timespec="seconds"),
            "source_dates": {"treasury": treasury[0][0], "ecb": ecb[0][0]},
            "sources": {"treasury": TREASURY_URL.format(now.year), "ecb": ECB_URL},
            "groups": {"forex": fx_rows, "treasury": bond_rows},
        }
        encoded = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
        archive = ROOT / "data" / "archive"
        archive.mkdir(parents=True, exist_ok=True)
        (ROOT / "data" / "latest.json").write_text(encoded, encoding="utf-8")
        (archive / f"{now.date().isoformat()}.json").write_text(encoded, encoding="utf-8")
        print(f"Saved ECB {ecb[0][0]} and Treasury {treasury[0][0]} reference rates")
        return 0
    except Exception as exc:
        print(f"Update failed; existing data kept: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
