"""Replace snapshot only after validating both EIA workbooks."""
import csv
from pathlib import Path
import httpx
import xlrd
from app import load


def series(code, frequency="w"):
    url = f"https://www.eia.gov/dnav/pet/hist_xls/{code}{frequency}.xls"
    r = httpx.get(url, timeout=45, follow_redirects=True)
    r.raise_for_status()
    book = xlrd.open_workbook(file_contents=r.content)
    sheet = book.sheet_by_name("Data 1")
    return {xlrd.xldate_as_datetime(sheet.cell_value(i,0),book.datemode).date():sheet.cell_value(i,1)
            for i in range(sheet.nrows) if sheet.cell_type(i,0)==xlrd.XL_CELL_DATE
            and sheet.cell_type(i,1)==xlrd.XL_CELL_NUMBER}


if __name__ == "__main__":
    dates,_ = load()
    prices = series("RWTC")
    stocks = series("W_EPC0_SAX_YCUOK_MBBL")
    temp = Path("weekly.tmp")
    with temp.open("w",newline="") as f:
        w = csv.writer(f,lineterminator="\n")
        w.writerow(["week","wti","stocks_kb"])
        for d in sorted(prices.keys() & stocks.keys()):
            if d>=dates[0]:
                w.writerow([d,prices[d],stocks[d]])
    new,_ = load(temp)
    if new[0]!=dates[0] or new[-1]<dates[-1]:
        raise ValueError("Incomplete download")
    temp.replace("weekly.csv")
    print("Updated through",new[-1])
