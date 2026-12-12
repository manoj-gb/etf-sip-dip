"""Recorded-response contracts for ETF universe parsers. No network."""

from __future__ import annotations

import io
import json
import zipfile
from datetime import date
from decimal import Decimal

from app.adapters.etf.amfi import parse_fundamentals_csv, parse_nav, parse_ter
from app.adapters.etf.broker_instruments import parse_nse_equities
from app.adapters.etf.niftyindices import parse_index_csv, parse_tri_payload
from app.adapters.etf.nse_bhavcopy import parse_bhavcopy
from app.adapters.etf.nse_etf_list import parse_etf_list

ETF_LIST = """\
Symbol,Underlying Asset,SecurityName,DateofListing,MarketLot,ISINNumber,FaceValue,ETF Underlying,Underlying Key
NIFTYBEES,Nifty 50,NIPINDETFNIFTYBEES,08-Jan-02,1,INF204KB14I2,1,EQUITY,Nifty 50
GOLDBEES,Gold,NIPINDETFGOLDBEES,19-Mar-07,1,INF204KB17I5,1,COMMODITY,GOLD
,Gold,MISSING,,,,,,
"""

UDIFF = """\
TradDt,ISIN,TckrSymb,SctySrs,OpnPric,HghPric,LwPric,ClsPric,TtlTradgVol,TtlTrfVal
2026-11-10,INF204KB14I2,NIFTYBEES,EQ,275.10,276.40,274.00,275.58,1000000,275580000.50
2026-11-10,INE002A01018,RELIANCE,EQ,1400,1410,1390,,500,700000
"""

LEGACY = """\
SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,ISIN
NIFTYBEES,EQ,275.10,276.40,274.00,275.58,275.50,276.40,1000000,275580000.50,10-NOV-2026,INF204KB14I2
"""

NAV = """\
Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Plan;Option;Net Asset Value;Date
Open Ended Schemes(Other Scheme - Other ETFs)
Nippon India Mutual Fund
123456;INF204KB14I2;-;Nippon India ETF Nifty BeES;Direct Plan;Growth;275.5800;10-Nov-2026
999999;INF000000000;-;Zero NAV Fund;Direct Plan;Growth;0.0000;10-Nov-2026
"""

NAV_LEGACY = """\
Scheme Code;ISIN Div Payout/ ISIN Growth;ISIN Div Reinvestment;Scheme Name;Net Asset Value;Date
Sample Mutual Fund
42;INF204KB14I2;-;Nippon India ETF Nifty BeES;275.5800;10-Nov-2026
"""

TER = """\
[{"Scheme_Name":"Nippon India ETF Nifty BeES","TER_Date":"2026-11-10T00:00:00.000Z","R_TER":"0.0500","D_TER":"0.0400"}]
"""

FUNDAMENTALS = """\
symbol,as_of,aum_inr,expense_ratio_pct
NIFTYBEES,2026-11-10,15000000000.50,0.05
"""


def _tri_body() -> str:
    inner = json.dumps(
        [
            {
                "Index Name": "Nifty 50",
                "Date": "10 Nov 2026",
                "TotalReturnsIndex": "35793.78",
                "NTR_Value": "31169.3",
            }
        ]
    )
    return json.dumps({"d": inner})


INDEX_CSV = """\
Date,Close,TotalReturnsIndex
10 Nov 2026,24500.50,35793.78
"""

SCRIP = """\
SEM_EXM_EXCH_ID,SEM_TRADING_SYMBOL,SEM_CUSTOM_SYMBOL,SEM_EXCH_INSTRUMENT_TYPE,SEM_SERIES
NSE,NIFTYBEES,Nippon India ETF Nifty 50 BeES,ETF,EQ
NSE,NIFTY-FUT,Nifty Future,FUTIDX,
"""


def test_etf_list_reads_symbol_isin_and_index() -> None:
    rows = parse_etf_list(ETF_LIST)
    assert [row.symbol for row in rows] == ["NIFTYBEES", "GOLDBEES"]
    nifty = rows[0]
    assert nifty.isin == "INF204KB14I2"
    assert nifty.listing_date == date(2002, 1, 8)
    assert nifty.underlying_index == "Nifty 50"
    assert nifty.asset_class == "EQUITY"
    assert nifty.source == "nse_etf_list"


def test_udiff_bhavcopy_keeps_decimal_prices_and_skips_blank_close() -> None:
    rows = parse_bhavcopy(UDIFF)
    assert len(rows) == 1
    bar = rows[0]
    assert bar.symbol == "NIFTYBEES"
    assert bar.trading_date == date(2026, 11, 10)
    assert bar.open == Decimal("275.10")
    assert bar.high == Decimal("276.40")
    assert bar.low == Decimal("274.00")
    assert bar.close == Decimal("275.58")
    assert bar.volume == 1000000
    assert bar.traded_value == Decimal("275580000.50")
    assert bar.isin == "INF204KB14I2"
    assert bar.series == "EQ"
    assert isinstance(bar.close, Decimal)


def test_legacy_bhavcopy_parses_the_pre_udiff_header() -> None:
    rows = parse_bhavcopy(LEGACY)
    assert rows[0].symbol == "NIFTYBEES"
    assert rows[0].trading_date == date(2026, 11, 10)
    assert rows[0].close == Decimal("275.58")


def test_bhavcopy_zip_uses_the_csv_inside() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("BhavCopy_NSE_CM_0_0_0_20261110_F_0000.csv", UDIFF)
    rows = parse_bhavcopy(buffer.getvalue())
    assert rows[0].close == Decimal("275.58")


def test_amfi_nav_carries_amc_and_drops_zero_nav() -> None:
    rows = parse_nav(NAV)
    assert len(rows) == 1
    assert rows[0].scheme_code == "123456"
    assert rows[0].isin == "INF204KB14I2"
    assert rows[0].amc == "Nippon India Mutual Fund"
    assert rows[0].plan == "Direct Plan"
    assert rows[0].nav == Decimal("275.5800")
    assert rows[0].as_of == date(2026, 11, 10)
    assert rows[0].source == "amfi_nav"


def test_amfi_nav_accepts_the_six_column_file() -> None:
    rows = parse_nav(NAV_LEGACY)
    assert rows[0].name == "Nippon India ETF Nifty BeES"
    assert rows[0].plan is None
    assert rows[0].nav == Decimal("275.5800")


def test_amfi_ter_reads_regular_and_direct() -> None:
    rows = parse_ter(TER)
    assert rows[0].scheme_name == "Nippon India ETF Nifty BeES"
    assert rows[0].as_of == date(2026, 11, 10)
    assert rows[0].regular_ter_pct == Decimal("0.0500")
    assert rows[0].direct_ter_pct == Decimal("0.0400")
    assert rows[0].source == "amfi_ter"


def test_fundamentals_csv_reads_aum_and_expense_ratio() -> None:
    rows = parse_fundamentals_csv(FUNDAMENTALS)
    assert rows[0].symbol == "NIFTYBEES"
    assert rows[0].as_of == date(2026, 11, 10)
    assert rows[0].aum_inr == Decimal("15000000000.50")
    assert rows[0].expense_ratio_pct == Decimal("0.05")


def test_niftyindices_tri_payload_parses_the_double_encoded_body() -> None:
    rows = parse_tri_payload(_tri_body())
    assert rows[0].name == "Nifty 50"
    assert rows[0].trading_date == date(2026, 11, 10)
    assert rows[0].tri_close == Decimal("35793.78")
    assert rows[0].close is None
    assert rows[0].source == "niftyindices"


def test_index_csv_reads_price_and_tri() -> None:
    rows = parse_index_csv(INDEX_CSV, name="Nifty 50")
    assert rows[0].close == Decimal("24500.50")
    assert rows[0].tri_close == Decimal("35793.78")
    assert rows[0].trading_date == date(2026, 11, 10)


def test_scrip_master_keeps_nse_equity_series_only() -> None:
    rows = parse_nse_equities(SCRIP)
    assert [row.symbol for row in rows] == ["NIFTYBEES"]
    assert rows[0].exchange == "NSE"
    assert rows[0].series == "EQ"
    assert rows[0].instrument_type == "ETF"
    assert rows[0].name == "Nippon India ETF Nifty 50 BeES"
    assert rows[0].source == "dhan_scrip_master"
