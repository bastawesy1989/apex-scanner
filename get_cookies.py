from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import json
import time

options = Options()
options.add_argument("--no-sandbox")
options.add_argument("--disable-dev-shm-usage")
options.add_argument("--window-size=1920,1080")
# NOT headless this time - you need to login manually!

driver = webdriver.Chrome(options=options)
driver.get("https://www.tradingview.com")

print("=================================")
print("LOGIN TO TRADINGVIEW IN THE BROWSER WINDOW")
print("Then come back here and press Enter")
print("=================================")
input("Press Enter after you've logged in...")

cookies = driver.get_cookies()
with open("tv_cookies.json", "w") as f:
    json.dump(cookies, f)

print("Cookies saved!")
driver.quit()
