import time
import pickle
import os
from pathlib import Path
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from typing import List, Dict, Optional


class LinkedInScraper:
    """LinkedIn scraper with persistent login session"""
    
    def __init__(self, email: str = None, password: str = None, headless: bool = False):
        """
        Initialize LinkedIn scraper
        
        Args:
            email: LinkedIn email (optional if cookies exist)
            password: LinkedIn password (optional if cookies exist)
            headless: Run in headless mode (not recommended for first login)
        """
        self.email = email
        self.password = password
        self.headless = headless
        self.driver = None
        self.cookies_file = "linkedin_cookies.pkl"
        self.is_logged_in = False
    
    def start_driver(self):
        """Initialize undetected Chrome driver"""
        options = uc.ChromeOptions()
        
        if self.headless:
            options.add_argument("--headless")
        
        # Anti-detection settings
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-gpu")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        self.driver = uc.Chrome(options=options)
        
        # Hide automation indicators
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
            """
        })
        
        print("[INFO] Chrome driver started")
    
    def save_cookies(self):
        """Save cookies to file for future sessions"""
        try:
            cookies = self.driver.get_cookies()
            with open(self.cookies_file, "wb") as f:
                pickle.dump(cookies, f)
            print(f"[INFO] Cookies saved to {self.cookies_file}")
        except Exception as e:
            print(f"[ERROR] Failed to save cookies: {e}")
    
    def load_cookies(self) -> bool:
        """Load cookies from file"""
        try:
            if not os.path.exists(self.cookies_file):
                print(f"[INFO] No cookies file found at {self.cookies_file}")
                return False
            
            with open(self.cookies_file, "rb") as f:
                cookies = pickle.load(f)
            
            # Navigate to LinkedIn first
            self.driver.get("https://www.linkedin.com")
            time.sleep(2)
            
            # Add cookies
            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    continue
            
            print("[INFO] Cookies loaded successfully")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to load cookies: {e}")
            return False
    
    def login(self, force_new: bool = False) -> bool:
        """
        Login to LinkedIn
        
        Args:
            force_new: Force new login even if cookies exist
        
        Returns:
            True if login successful
        """
        if not self.driver:
            self.start_driver()
        
        # Try loading cookies first (unless force_new)
        if not force_new and self.load_cookies():
            # Verify if cookies still valid
            self.driver.refresh()
            time.sleep(3)
            
            if "feed" in self.driver.current_url or "mynetwork" in self.driver.current_url:
                print("[SUCCESS] Logged in using saved cookies")
                self.is_logged_in = True
                return True
            else:
                print("[INFO] Cookies expired, need fresh login")
        
        # Fresh login required
        if not self.email or not self.password:
            print("\n" + "="*60)
            print("MANUAL LOGIN REQUIRED")
            print("="*60)
            print("\n1. A Chrome window will open")
            print("2. Login to LinkedIn manually")
            print("3. After successful login, return here")
            print("4. Press ENTER to continue...\n")
            
            self.driver.get("https://www.linkedin.com/login")
            input("Press ENTER after you've logged in manually...")
            
            # Save cookies after manual login
            self.save_cookies()
            self.is_logged_in = True
            return True
        
        # Automated login
        try:
            print("[INFO] Performing automated login...")
            self.driver.get("https://www.linkedin.com/login")
            time.sleep(2)
            
            # Enter email
            email_field = WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.ID, "username"))
            )
            email_field.clear()
            email_field.send_keys(self.email)
            time.sleep(1)
            
            # Enter password
            password_field = self.driver.find_element(By.ID, "password")
            password_field.clear()
            password_field.send_keys(self.password)
            time.sleep(1)
            
            # Click login button
            login_button = self.driver.find_element(By.CSS_SELECTOR, "button[type='submit']")
            login_button.click()
            
            time.sleep(5)
            
            # Check if login successful
            if "feed" in self.driver.current_url or "checkpoint" in self.driver.current_url:
                print("[SUCCESS] Login successful!")
                
                # Handle security checkpoint if it appears
                if "checkpoint" in self.driver.current_url:
                    print("\n[SECURITY] LinkedIn security checkpoint detected!")
                    print("Please complete the verification in the browser...")
                    input("Press ENTER after completing verification...")
                
                self.save_cookies()
                self.is_logged_in = True
                return True
            else:
                print("[ERROR] Login failed. Please check credentials.")
                return False
                
        except Exception as e:
            print(f"[ERROR] Login error: {e}")
            return False
    
    def search_jobs(self, role: str, location: str = "India", max_jobs: int = 100) -> List[Dict]:
        """
        Search for jobs (requires login)
        
        Args:
            role: Job search query
            location: Location filter
            max_jobs: Maximum number of jobs to scrape
        
        Returns:
            List of job dictionaries
        """
        if not self.is_logged_in:
            print("[ERROR] Not logged in. Call login() first.")
            return []
        
        jobs = []
        
        try:
            # Build search URL with filters
            url = (
                f"https://www.linkedin.com/jobs/search/?"
                f"keywords={role.replace(' ', '%20')}&"
                f"location={location.replace(' ', '%20')}&"
                f"f_E=2&"  # Entry level
                f"f_TPR=r86400"  # Last 24 hours
            )
            
            print(f"\n[INFO] Searching LinkedIn for: {role}")
            print(f"[INFO] URL: {url}")
            
            self.driver.get(url)
            time.sleep(4)
            
            # Scroll to load jobs
            print("[INFO] Loading job cards...")
            for i in range(5):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(2)
                print(f"[SCROLL] {i + 1}/5")

                ###########
                
                job_cards = WebDriverWait(self.driver, 10).until(
                    EC.presence_of_all_elements_located(
                        (By.XPATH, "//li[@role='listitem']")
                    )
                )

                jobs = []
                for idx, card in enumerate(job_cards[:max_jobs]):
                    try:
                        title = card.find_element(By.XPATH, ".//a//span[1]").text.strip()
                        company = card.find_element(By.XPATH, ".//a//span[2]").text.strip()
                        location_text = card.find_element(By.XPATH, ".//span[contains(@class,'job-search-card__location')]").text.strip()
                        job_url = card.find_element(By.XPATH, ".//a").get_attribute("href")
                        posted = card.find_element(By.XPATH, ".//time").text.strip()

                        jobs.append({
                            "title": title,
                            "company": company,
                            "location": location_text,
                            "apply_link": job_url,
                            "posted": posted,
                            "source": "LinkedIn"
                        })
                        print(f"[{idx+1}/{max_jobs}] {title} at {company}")
                    except Exception as e:
                        print(f"[ERROR] Failed to parse job card: {e}")
                        continue

                    ########
            print(f"\n[SUCCESS] Scraped {len(jobs)} jobs from LinkedIn")
            
        except Exception as e:
            print(f"[ERROR] Search failed: {e}")
        
        return jobs
    
    def scrape_job_details(self, job_url: str) -> Dict:
        """
        Scrape full job details from job page
        
        Args:
            job_url: LinkedIn job URL
        
        Returns:
            Dictionary with detailed job info
        """
        try:
            self.driver.get(job_url)
            time.sleep(3)
            
            # Extract detailed information
            title = self.driver.find_element(By.CSS_SELECTOR, "h1.jobs-unified-top-card__job-title").text.strip()
            company = self.driver.find_element(By.CSS_SELECTOR, "a.jobs-unified-top-card__company-name").text.strip()
            location = self.driver.find_element(By.CSS_SELECTOR, "span.jobs-unified-top-card__bullet").text.strip()
            
            # Get full description
            description = self.driver.find_element(By.CSS_SELECTOR, "div.jobs-description__content").text.strip()
            
            # Get job criteria (seniority, employment type, etc.)
            criteria = {}
            try:
                criteria_items = self.driver.find_elements(By.CSS_SELECTOR, "li.jobs-unified-top-card__job-insight")
                for item in criteria_items:
                    criteria[item.text.split("\n")[0]] = item.text.split("\n")[1] if len(item.text.split("\n")) > 1 else ""
            except:
                pass
            
            return {
                "title": title,
                "company": company,
                "location": location,
                "description": description,
                "criteria": criteria,
                "apply_link": job_url,
                "source": "LinkedIn"
            }
            
        except Exception as e:
            print(f"[ERROR] Failed to scrape job details: {e}")
            return {}
    
    def close(self):
        """Close the browser"""
        if self.driver:
            self.driver.quit()
            print("[INFO] Browser closed")


# ============================================================================
# HELPER FUNCTIONS
# ============================================================================

def setup_linkedin_credentials():
    """Setup LinkedIn credentials (one-time)"""
    print("\n" + "="*60)
    print("LINKEDIN CREDENTIALS SETUP")
    print("="*60)
    print("\nOptions:")
    print("1. Manual Login (Recommended for first time)")
    print("2. Automated Login (requires email/password)")
    print("\nChoice: ", end="")
    
    choice = input().strip()
    
    if choice == "1":
        return None, None  # Will trigger manual login
    else:
        email = input("LinkedIn Email: ").strip()
        password = input("LinkedIn Password: ").strip()
        return email, password


# ============================================================================
# USAGE EXAMPLES
# ============================================================================

def example_first_time_login():
    """Example: First time login (saves cookies for future)"""
    print("\n" + "="*60)
    print("EXAMPLE 1: First Time Login")
    print("="*60)
    
    # Option 1: Manual login (safest)
    scraper = LinkedInScraper()
    success = scraper.login()  # Will prompt for manual login
    
    if success:
        # Now you can scrape
        jobs = scraper.search_jobs("backend", max_jobs=250)
        print(f"\nFound {len(jobs)} jobs")
        
        # Print first 3 jobs
        for job in jobs[:3]:
            print(f"\n- {job['title']}")
            print(f"  Company: {job['company']}")
            print(f"  Location: {job['location']}")
    
    scraper.close()


def example_with_saved_cookies():
    """Example: Login using saved cookies (fast)"""
    print("\n" + "="*60)
    print("EXAMPLE 2: Login with Saved Cookies")
    print("="*60)
    
    # If cookies exist, this will be instant
    scraper = LinkedInScraper()
    success = scraper.login()
    
    if success:
        jobs = scraper.search_jobs("python developer", max_jobs=100)
        print(f"\nFound {len(jobs)} jobs")
    
    scraper.close()


def example_automated_login():
    """Example: Automated login with credentials"""
    print("\n" + "="*60)
    print("EXAMPLE 3: Automated Login")
    print("="*60)
    
    # Replace with your credentials
    EMAIL = "your-email@example.com"
    PASSWORD = "your-password"
    
    scraper = LinkedInScraper(email=EMAIL, password=PASSWORD)
    success = scraper.login()
    
    if success:
        jobs = scraper.search_jobs("backend engineer", max_jobs=75)
        print(f"\nFound {len(jobs)} jobs")
    
    scraper.close()


def example_detailed_scraping():
    """Example: Scrape job details"""
    print("\n" + "="*60)
    print("EXAMPLE 4: Detailed Job Scraping")
    print("="*60)
    
    scraper = LinkedInScraper()
    scraper.login()
    
    # First get job list
    jobs = scraper.search_jobs("frontend developer", max_jobs=10)
    
    # Then get details for first job
    if jobs:
        print(f"\nGetting details for: {jobs[0]['title']}")
        details = scraper.scrape_job_details(jobs[0]['apply_link'])
        print(f"\nFull description ({len(details.get('description', ''))} chars):")
        print(details.get('description', '')[:200] + "...")
    
    scraper.close()


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("LINKEDIN SCRAPER WITH LOGIN")
    print("="*60)
    
    print("\nWhich example do you want to run?")
    print("1. First time login (manual)")
    print("2. Login with saved cookies")
    print("3. Automated login")
    print("4. Detailed job scraping")
    print("\nChoice (1-4): ", end="")
    
    choice = input().strip()
    
    if choice == "1":
        example_first_time_login()
    elif choice == "2":
        example_with_saved_cookies()
    elif choice == "3":
        example_automated_login()
    elif choice == "4":
        example_detailed_scraping()
    else:
        print("Invalid choice")
        
        # Default: run first time login
        print("\nRunning first time login example...")
        example_first_time_login()