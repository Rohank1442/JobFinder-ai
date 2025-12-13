import time
import pickle
import os
import re
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from typing import List, Dict


class WellfoundScraper:
    """
    Wellfound (AngelList) scraper with authentication
    """
    
    def __init__(self, email: str = None, password: str = None, headless: bool = False):
        self.email = email
        self.password = password
        self.headless = headless
        self.driver = None
        self.cookies_file = "wellfound_cookies.pkl"
        self.is_logged_in = False
    
    def start_driver(self):
        """Start Chrome driver"""
        options = uc.ChromeOptions()
        
        if self.headless:
            options.add_argument("--headless")
        
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--start-maximized")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        self.driver = uc.Chrome(options=options)
        
        # Hide webdriver flag
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
            """
        })
        
        print("[INFO] Chrome driver started")
    
    def save_cookies(self):
        """Save session cookies"""
        try:
            cookies = self.driver.get_cookies()
            with open(self.cookies_file, "wb") as f:
                pickle.dump(cookies, f)
            print(f"[INFO] Cookies saved to {self.cookies_file}")
        except Exception as e:
            print(f"[ERROR] Failed to save cookies: {e}")
    
    def load_cookies(self) -> bool:
        """Load saved cookies"""
        try:
            if not os.path.exists(self.cookies_file):
                print(f"[INFO] No cookies found at {self.cookies_file}")
                return False
            
            with open(self.cookies_file, "rb") as f:
                cookies = pickle.load(f)
            
            self.driver.get("https://wellfound.com")
            time.sleep(2)
            
            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                except:
                    continue
            
            print("[INFO] Cookies loaded")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to load cookies: {e}")
            return False
    
    def login(self, force_new: bool = False) -> bool:
        """
        Login to Wellfound
        
        Returns:
            True if login successful
        """
        if not self.driver:
            self.start_driver()
        
        # Try cookies first
        if not force_new and self.load_cookies():
            self.driver.refresh()
            time.sleep(3)
            
            # Check if logged in
            if "/jobs" in self.driver.current_url and "/login" not in self.driver.current_url:
                print("[SUCCESS] Logged in using saved cookies")
                self.is_logged_in = True
                return True
            else:
                print("[INFO] Cookies expired, need fresh login")
        
        # Manual login
        print("\n" + "="*60)
        print("WELLFOUND LOGIN REQUIRED")
        print("="*60)
        print("\n1. A Chrome window will open")
        print("2. Login to Wellfound manually (or sign up)")
        print("3. After login, you'll see the jobs page")
        print("4. Return here and press ENTER")
        print("\nNote: Wellfound is free to use!\n")
        
        self.driver.get("https://wellfound.com/login")
        
        input("Press ENTER after you've logged in...")
        
        # Verify login
        time.sleep(2)
        if "/jobs" in self.driver.current_url:
            print("[SUCCESS] Login successful!")
            self.save_cookies()
            self.is_logged_in = True
            return True
        else:
            print("[ERROR] Login may have failed. Current URL:", self.driver.current_url)
            return False
    
    def search_jobs(self, role: str = "engineering", location: str = "remote", max_jobs: int = 50) -> List[Dict]:
        """
        Search for jobs on Wellfound
        
        Args:
            role: Job role/keywords
            location: Location filter
            max_jobs: Maximum jobs to scrape
        
        Returns:
            List of jobs
        """
        if not self.is_logged_in:
            print("[ERROR] Not logged in. Call login() first.")
            return []
        
        jobs = []
        seen_urls = set()
        
        try:
            # Build search URL
            url = f"https://wellfound.com/jobs?query={role.replace(' ', '%20')}"
            
            if location.lower() != "all":
                url += f"&location={location}"
            
            print(f"\n[INFO] Searching Wellfound for: {role}")
            print(f"[INFO] URL: {url}")
            
            self.driver.get(url)
            time.sleep(5)
            
            # Scroll to load jobs
            print("[INFO] Loading jobs...")
            for i in range(10):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                print(f"[SCROLL] {i+1}/10")
            
            # Save HTML for debugging
            with open("wellfound_logged_in.html", "w", encoding="utf-8") as f:
                f.write(self.driver.page_source)
            print("[DEBUG] Saved HTML to wellfound_logged_in.html")
            
            # Strategy 1: Find all job cards using multiple selectors
            selectors = [
                "div[class*='JobSearchResult']",
                "div[class*='jobCard']",
                "div[class*='job-card']",
                "a[href*='/jobs/']",
                "div[data-test='job-card']",
            ]
            
            all_elements = []
            for selector in selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    print(f"[INFO] Found {len(elements)} elements with selector: {selector}")
                    all_elements.extend(elements)
            
            # Deduplicate elements
            unique_elements = list({id(el): el for el in all_elements}.values())
            print(f"[INFO] Processing {len(unique_elements)} unique elements")
            
            for element in unique_elements:
                try:
                    # Get all links within element
                    links = element.find_elements(By.TAG_NAME, "a")
                    
                    for link in links:
                        href = link.get_attribute("href")
                        
                        if not href or "/jobs/" not in href or "/jobs/home" in href:
                            continue
                        
                        if href in seen_urls:
                            continue
                        
                        seen_urls.add(href)
                        
                        # Extract job details from parent element
                        parent = element
                        text = parent.text.strip()
                        lines = [l.strip() for l in text.split('\n') if l.strip()]
                        
                        if len(lines) < 2:
                            continue
                        
                        # Parse job info
                        title = lines[0]
                        company = lines[1] if len(lines) > 1 else "Unknown"
                        
                        # Find location
                        location_text = "Remote"
                        for line in lines:
                            if any(word in line.lower() for word in ['remote', 'hybrid', 'onsite', 'usa', 'india']):
                                location_text = line
                                break
                        
                        # Find salary/equity if present
                        compensation = ""
                        for line in lines:
                            if any(word in line.lower() for word in ['$', 'equity', 'salary', 'k-']):
                                compensation = line
                                break
                        
                        jobs.append({
                            "title": title,
                            "company": company,
                            "location": location_text,
                            "compensation": compensation,
                            "apply_link": href,
                            "posted": "Active",
                            "source": "Wellfound"
                        })
                        
                        print(f"[{len(jobs)}] {title} at {company}")
                        
                        if len(jobs) >= max_jobs:
                            break
                    
                    if len(jobs) >= max_jobs:
                        break
                        
                except Exception as e:
                    continue
            
            # Strategy 2: If no jobs found, try extracting from all links
            if len(jobs) == 0:
                print("\n[INFO] Trying alternative method...")
                all_links = self.driver.find_elements(By.TAG_NAME, "a")
                
                for link in all_links:
                    try:
                        href = link.get_attribute("href")
                        
                        if not href or "/jobs/" not in href:
                            continue
                        
                        # Filter out navigation links
                        if any(x in href for x in ["/jobs/home", "/jobs/applications", "/jobs/saved"]):
                            continue
                        
                        if href in seen_urls:
                            continue
                        
                        seen_urls.add(href)
                        
                        # Get text from link
                        text = link.text.strip()
                        if len(text) < 3:
                            continue
                        
                        jobs.append({
                            "title": text.split('\n')[0] if text else "Unknown Title",
                            "company": "See Link",
                            "location": location,
                            "apply_link": href,
                            "posted": "Active",
                            "source": "Wellfound"
                        })
                        
                        if len(jobs) >= max_jobs:
                            break
                            
                    except:
                        continue
            
            print(f"\n[SUCCESS] Scraped {len(jobs)} jobs from Wellfound")
            
        except Exception as e:
            print(f"[ERROR] Search failed: {e}")
            import traceback
            traceback.print_exc()
        
        return jobs
    
    def get_job_details(self, job_url: str) -> Dict:
        """
        Get detailed job information
        
        Args:
            job_url: Job URL
        
        Returns:
            Dictionary with job details
        """
        try:
            self.driver.get(job_url)
            time.sleep(3)
            
            # Extract all text content
            body_text = self.driver.find_element(By.TAG_NAME, "body").text
            
            # Try to find structured data
            title = ""
            company = ""
            description = ""
            
            # Look for headings
            headings = self.driver.find_elements(By.CSS_SELECTOR, "h1, h2, h3")
            if headings:
                title = headings[0].text.strip()
                if len(headings) > 1:
                    company = headings[1].text.strip()
            
            return {
                "title": title,
                "company": company,
                "description": body_text[:1000],
                "url": job_url,
                "source": "Wellfound"
            }
            
        except Exception as e:
            print(f"[ERROR] Failed to get job details: {e}")
            return {}
    
    def close(self):
        """Close browser"""
        if self.driver:
            self.driver.quit()
            print("[INFO] Browser closed")


# ============================================================================
# USAGE EXAMPLES
# ============================================================================

def example_first_time():
    """First time usage - requires manual login"""
    print("\n" + "="*60)
    print("WELLFOUND SCRAPER - FIRST TIME SETUP")
    print("="*60)
    
    scraper = WellfoundScraper()
    
    # Login (manual)
    if scraper.login():
        # Search jobs
        jobs = scraper.search_jobs(
            role="software engineer",
            location="remote",
            max_jobs=30
        )
        
        print(f"\nFound {len(jobs)} jobs:")
        for i, job in enumerate(jobs[:5], 1):
            print(f"\n{i}. {job['title']}")
            print(f"   Company: {job['company']}")
            print(f"   Location: {job['location']}")
            print(f"   Link: {job['apply_link']}")
    
    scraper.close()


def example_with_cookies():
    """Subsequent usage - uses saved cookies"""
    print("\n" + "="*60)
    print("WELLFOUND SCRAPER - USING SAVED SESSION")
    print("="*60)
    
    scraper = WellfoundScraper()
    
    if scraper.login():
        jobs = scraper.search_jobs(
            role="python developer",
            location="remote",
            max_jobs=20
        )
        
        print(f"\nFound {len(jobs)} jobs")
    
    scraper.close()


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("WELLFOUND AUTHENTICATED SCRAPER")
    print("="*60)
    
    print("\nOptions:")
    print("1. First time login")
    print("2. Use saved cookies")
    print("\nChoice (1-2): ", end="")
    
    choice = input().strip()
    
    if choice == "1":
        example_first_time()
    else:
        example_with_cookies()