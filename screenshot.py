from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time
import os
import json

TICKERS = [
    "SGLN", "SOUN", "ONDS", "CRML", "BGMS", "KEEL", "QTTB", "SERV", 
    "POET", "EQX", "SOFI", "NVTS", "CDE", "RGTI", "QBTS", "USAR", 
    "ALGM", "APLD", "HYMC", "MP", "GM", "NEM", "PLTR", "MRVL", "NBIS", 
    "NVDA", "GOOG", "MSFT", "AMD", "STX", "RMAP", "PHSP", "SSLN", 
    "IONQ", "UUUU"
]

TIMEFRAMES = {
    "15m": "15",
    "1h": "60",
    "4h": "240",
    "1D": "D"
}

OUTPUT_DIR = "screenshots"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def get_driver():
    options = Options()
    options.add_argument("--headless")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1920,1080")
    driver = webdriver.Chrome(options=options)
    return driver

def load_cookies(driver):
    print("Loading saved session...")
    driver.get("https://www.tradingview.com")
    time.sleep(2)
    with open("tv_cookies.json", "r") as f:
        cookies = json.load(f)
    for cookie in cookies:
        try:
            driver.add_cookie(cookie)
        except:
            pass
    driver.refresh()
    time.sleep(3)
    print("Session loaded!")

def screenshot_ticker(driver, ticker, tf_name, tf_value):
    url = f"https://www.tradingview.com/chart/?symbol={ticker}&interval={tf_value}"
    print(f"  Loading {ticker} {tf_name}...")
    driver.get(url)
    time.sleep(4)
    filename = f"{OUTPUT_DIR}/{ticker}_{tf_name}.png"
    driver.save_screenshot(filename)

print("Starting screenshot bot...")
driver = get_driver()
load_cookies(driver)

total = len(TICKERS) * len(TIMEFRAMES)
count = 0

for ticker in TICKERS:
    print(f"\n📸 Screenshotting {ticker}...")
    for tf_name, tf_value in TIMEFRAMES.items():
        screenshot_ticker(driver, ticker, tf_name, tf_value)
        count += 1
        print(f"  Progress: {count}/{total}")

driver.quit()
print("\nDone! All screenshots saved.")
