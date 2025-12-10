import time
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


def scrape_linkedin_jobs(role: str):
    url = (
        "https://www.linkedin.com/jobs/search/?keywords="
        + role.replace(" ", "%20")
        + "&location=India&f_TPR=r86400"   # last 24 hours
    )

    options = uc.ChromeOptions()
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-blink-features")
    options.add_argument("--disable-gpu")
    options.add_argument("--start-maximized")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--no-first-run")
    options.add_argument("--no-default-browser-check")


    driver = uc.Chrome(options=options)

    jobs = []
    
    try:
        driver.get(url)

        # Wait until job results container loads
        WebDriverWait(driver, 15).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, "ul.jobs-search__results-list"))
        )

        time.sleep(3)  # small buffer for full DOM load

        # SCROLL 3 TIMES TO LOAD MORE JOBS
        for _ in range(3):
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)

        # Selectors that WON'T break easily
        job_cards = driver.find_elements(By.CSS_SELECTOR, "li[data-occludable-job-id]")

        for card in job_cards:
            try:
                title_el = card.find_element(By.CSS_SELECTOR, "h3")
                company_el = card.find_element(By.CSS_SELECTOR, "h4")
                link_el = card.find_element(By.CSS_SELECTOR, "a")

                title = title_el.text.strip()
                company = company_el.text.strip()
                link = link_el.get_attribute("href")

                jobs.append({
                    "title": title,
                    "company": company,
                    "apply_link": link
                })
            except:
                continue

    except Exception as e:
        print("Error scraping LinkedIn:", e)

    finally:
        driver.quit()

    return jobs
