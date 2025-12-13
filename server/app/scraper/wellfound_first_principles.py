"""
Wellfound Scraper - Fixed to navigate to Jobs section specifically
"""

import time
import pickle
import os
import re
from typing import List, Dict, Optional
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class WellfoundScraperV2:
    """
    Wellfound scraper with detailed job inspection
    Fixed to navigate to Jobs section specifically
    """
    
    def __init__(self, headless: bool = False):
        """
        Initialize scraper
        
        Args:
            headless: Run browser in headless mode (False for debugging)
        """
        self.headless = headless
        self.driver = None
        self.cookies_file = "wellfound_session.pkl"
        self.is_logged_in = False
        
        print(f"[INIT] Wellfound Scraper initialized (headless={headless})")
    
    def start_browser(self):
        """Step 1: Start browser with anti-detection"""
        print("\n[STEP 1] Starting browser...")
        
        options = uc.ChromeOptions()
        
        if self.headless:
            options.add_argument("--headless=new")
        
        # Anti-detection
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--start-maximized")
        options.add_argument("--disable-gpu")
        
        # Set realistic user agent
        options.add_argument(
            "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/120.0.0.0 Safari/537.36"
        )
        
        self.driver = uc.Chrome(options=options)
        
        # Hide webdriver flag
        self.driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
            "source": """
                Object.defineProperty(navigator, 'webdriver', {
                    get: () => undefined
                });
                Object.defineProperty(navigator, 'plugins', {
                    get: () => [1, 2, 3, 4, 5]
                });
                Object.defineProperty(navigator, 'languages', {
                    get: () => ['en-US', 'en']
                });
            """
        })
        
        print("[STEP 1] ✓ Browser started successfully")
    
    def save_session(self):
        """Save cookies for future sessions"""
        try:
            cookies = self.driver.get_cookies()
            with open(self.cookies_file, "wb") as f:
                pickle.dump(cookies, f)
            print(f"[SESSION] Saved to {self.cookies_file}")
        except Exception as e:
            print(f"[ERROR] Failed to save session: {e}")
    
    def load_session(self) -> bool:
        """Load saved session"""
        if not os.path.exists(self.cookies_file):
            print(f"[SESSION] No saved session found")
            return False
        
        try:
            with open(self.cookies_file, "rb") as f:
                cookies = pickle.load(f)
            
            # Go to Wellfound first
            self.driver.get("https://wellfound.com")
            time.sleep(2)
            
            # Add cookies
            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                except Exception as e:
                    continue
            
            print(f"[SESSION] Loaded saved session")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to load session: {e}")
            return False
    
    def login(self) -> bool:
        """Step 2: Login to Wellfound"""
        print("\n[STEP 2] Logging in to Wellfound...")
        
        if not self.driver:
            self.start_browser()
        
        # Try loading saved session
        if self.load_session():
            # Navigate to jobs section specifically
            self.driver.get("https://wellfound.com/jobs")
            time.sleep(3)
            
            # Check if we're on jobs page (not login page)
            current_url = self.driver.current_url
            if "/login" not in current_url and "/signup" not in current_url:
                print("[STEP 2] ✓ Logged in using saved session")
                self.is_logged_in = True
                return True
            else:
                print("[SESSION] Session expired, need fresh login")
        
        # Manual login required
        print("\n" + "="*70)
        print("  MANUAL LOGIN REQUIRED")
        print("="*70)
        print("\n  📌 Steps:")
        print("  1. A browser window will open")
        print("  2. Login to Wellfound (or sign up if you don't have an account)")
        print("  3. After login, you should see the homepage")
        print("  4. Come back here and press ENTER")
        print("\n  Note: Wellfound is free for job seekers!")
        print("="*70 + "\n")
        
        self.driver.get("https://wellfound.com/login")
        time.sleep(2)
        
        input("  ⏸  Press ENTER after you've logged in... ")
        
        # Navigate to jobs section
        print("[INFO] Navigating to jobs section...")
        self.driver.get("https://wellfound.com/jobs")
        time.sleep(3)
        
        # Verify we're on jobs page
        current_url = self.driver.current_url
        
        if "/jobs" in current_url and "/login" not in current_url:
            print("\n[STEP 2] ✓ Login successful!")
            self.save_session()
            self.is_logged_in = True
            return True
        else:
            print(f"\n[ERROR] Login verification failed")
            print(f"[ERROR] Current URL: {current_url}")
            return False
    
    def navigate_to_jobs_search(self, role: str, location: str = "remote") -> bool:
        """Step 3: Navigate specifically to job search results"""
        print(f"\n[STEP 3] Navigating to job search for '{role}'...")
        
        if not self.is_logged_in:
            print("[ERROR] Not logged in. Call login() first.")
            return False
        
        # IMPORTANT: Use the direct job search URL format
        # Format: /role/r/{role-slug}?location=...
        role_slug = role.lower().replace(" ", "-")
        
        # Try different URL patterns
        urls_to_try = [
            # Pattern 1: Role-based search
            f"https://wellfound.com/role/r/{role_slug}",
            # Pattern 2: Query-based search  
            f"https://wellfound.com/jobs?query={role.replace(' ', '%20')}",
            # Pattern 3: Jobs homepage with filter
            f"https://wellfound.com/jobs"
        ]
        
        for i, url in enumerate(urls_to_try, 1):
            print(f"[STEP 3] Trying URL pattern {i}: {url}")
            self.driver.get(url)
            time.sleep(5)
            
            # Check if we see job listings
            page_text = self.driver.find_element(By.TAG_NAME, "body").text.lower()
            
            # Look for indicators that we're on jobs page
            job_indicators = ["apply", "startup", "company", "location", "remote", "salary"]
            indicators_found = sum(1 for ind in job_indicators if ind in page_text)
            
            print(f"[DEBUG] Job indicators found: {indicators_found}/6")
            
            if indicators_found >= 3:
                print(f"[STEP 3] ✓ Successfully navigated to jobs page")
                
                # Save HTML for debugging
                with open("wellfound_jobs_page.html", "w", encoding="utf-8") as f:
                    f.write(self.driver.page_source)
                print("[DEBUG] Saved page HTML to wellfound_jobs_page.html")
                
                return True
        
        print("[ERROR] Could not navigate to jobs page")
        return False
    
    def scroll_to_load_jobs(self, scrolls: int = 10):
        """Step 4: Scroll to load all job cards"""
        print(f"\n[STEP 4] Loading jobs (scrolling {scrolls} times)...")
        
        for i in range(scrolls):
            # Scroll to bottom
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            
            # Show progress
            if (i + 1) % 3 == 0:
                print(f"[STEP 4] Scrolled {i + 1}/{scrolls} times...")
        
        print("[STEP 4] ✓ All jobs loaded")
    
    def extract_job_urls_from_page(self) -> List[str]:
        """Step 5: Extract job URLs from current page"""
        print(f"\n[STEP 5] Extracting job URLs from page...")
        
        job_urls = []
        seen_urls = set()
        
        # Strategy 1: Look for specific job link patterns
        print("[STEP 5] Strategy 1: Looking for job links...")
        
        # Find all links
        all_links = self.driver.find_elements(By.TAG_NAME, "a")
        print(f"[DEBUG] Total links on page: {len(all_links)}")
        
        for link in all_links:
            try:
                href = link.get_attribute("href")
                
                if not href:
                    continue
                
                # Valid job URL patterns for Wellfound
                valid_patterns = [
                    "/jobs/",           # Direct job links
                    "/role/",           # Role-based links
                    "/company/",        # Company job links
                ]
                
                # Invalid patterns to exclude
                invalid_patterns = [
                    "/jobs/home",
                    "/jobs/applications",
                    "/jobs/saved",
                    "/jobs/search",
                    "/login",
                    "/signup"
                ]
                
                # Check if URL matches pattern
                is_job_url = any(pattern in href for pattern in valid_patterns)
                is_invalid = any(pattern in href for pattern in invalid_patterns)
                
                if is_job_url and not is_invalid:
                    # Clean URL
                    clean_url = href.split("?")[0].split("#")[0]
                    
                    if clean_url not in seen_urls and "wellfound.com" in clean_url:
                        seen_urls.add(clean_url)
                        job_urls.append(clean_url)
            
            except Exception as e:
                continue
        
        print(f"[STEP 5] Found {len(job_urls)} potential job URLs")
        
        # Strategy 2: If few URLs found, try extracting from visible text
        if len(job_urls) < 5:
            print("[STEP 5] Strategy 2: Extracting from visible job cards...")
            
            # Look for common job card elements
            job_card_selectors = [
                "div[class*='job']",
                "div[class*='card']",
                "article",
                "li[class*='result']"
            ]
            
            for selector in job_card_selectors:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                print(f"[DEBUG] Found {len(elements)} elements with selector: {selector}")
                
                for element in elements:
                    try:
                        # Find link within element
                        links = element.find_elements(By.TAG_NAME, "a")
                        for link in links:
                            href = link.get_attribute("href")
                            if href and "/jobs/" in href and href not in seen_urls:
                                clean_url = href.split("?")[0]
                                seen_urls.add(clean_url)
                                job_urls.append(clean_url)
                    except:
                        continue
        
        # Remove duplicates and sort
        job_urls = list(dict.fromkeys(job_urls))
        
        print(f"[STEP 5] ✓ Final count: {len(job_urls)} unique job URLs")
        
        # Print first few for debugging
        if job_urls:
            print("\n[DEBUG] Sample URLs:")
            for url in job_urls[:3]:
                print(f"  - {url}")
        else:
            print("\n[WARNING] No job URLs found!")
            print("[WARNING] Page might need manual inspection")
        
        return job_urls
    
    def extract_experience_from_job(self, job_url: str) -> Dict:
        """Step 6: Open job page and extract details including experience"""
        print(f"\n[STEP 6] Opening job: {job_url}")
        
        try:
            # Open job page
            self.driver.get(job_url)
            time.sleep(3)
            
            # Extract all text from page
            page_text = self.driver.find_element(By.TAG_NAME, "body").text.lower()
            
            # Extract job title
            title = "Unknown Title"
            try:
                # Try multiple selectors for title
                title_selectors = ["h1", "h2", "[class*='title']", "[class*='heading']"]
                for selector in title_selectors:
                    try:
                        title_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        title = title_elem.text.strip()
                        if title and len(title) > 3:
                            break
                    except:
                        continue
            except:
                pass
            
            # Extract company
            company = "Unknown Company"
            try:
                # Look for company name
                company_selectors = [
                    "a[href*='/company/']",
                    "[class*='company']",
                    "h2", "h3"
                ]
                for selector in company_selectors:
                    try:
                        company_elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        potential_company = company_elem.text.strip()
                        if potential_company and len(potential_company) > 2 and potential_company != title:
                            company = potential_company
                            break
                    except:
                        continue
            except:
                pass
            
            # Extract location
            location = "Remote"
            location_keywords = ["remote", "hybrid", "onsite", "india", "usa", "bangalore", "delhi", "mumbai"]
            for keyword in location_keywords:
                if keyword in page_text:
                    location = keyword.capitalize()
                    break
            
            # === EXPERIENCE DETECTION ===
            print(f"[STEP 6] Analyzing experience requirements...")
            
            experience_data = self._analyze_experience_requirement(page_text)
            
            # Build job object
            job_data = {
                "title": title,
                "company": company,
                "location": location,
                "apply_link": job_url,
                "experience_min": experience_data["min_years"],
                "experience_max": experience_data["max_years"],
                "experience_text": experience_data["text"],
                "is_fresher_friendly": experience_data["is_fresher_friendly"],
                "confidence": experience_data["confidence"],
                "source": "Wellfound"
            }
            
            # Print analysis
            if job_data["is_fresher_friendly"]:
                print(f"[STEP 6] ✓ FRESHER FRIENDLY: {title} - {experience_data['text']}")
            else:
                print(f"[STEP 6] ✗ NOT FOR FRESHERS: {title} - {experience_data['text']}")
            
            return job_data
            
        except Exception as e:
            print(f"[ERROR] Failed to extract job details: {e}")
            return None
    
    def _analyze_experience_requirement(self, page_text: str) -> Dict:
        """
        Analyze page text to determine experience requirement
        
        Returns:
            {
                "min_years": int,
                "max_years": int,
                "text": str (original text found),
                "is_fresher_friendly": bool,
                "confidence": float (0-1)
            }
        """
        
        # === Method 1: Look for explicit patterns ===
        
        # Pattern: "0-2 years", "1-3 years", "2+ years", etc.
        patterns = [
            r'(\d+)\s*-\s*(\d+)\s*years?',           # "0-2 years", "1-3 years"
            r'(\d+)\+\s*years?',                      # "2+ years", "3+ years"
            r'(\d+)\s*years?\s*of\s*experience',     # "2 years of experience"
            r'(\d+)\s*years?\s*experience',          # "2 years experience"
            r'minimum\s*(\d+)\s*years?',             # "minimum 2 years"
            r'at\s*least\s*(\d+)\s*years?',          # "at least 2 years"
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, page_text)
            
            if matches:
                if isinstance(matches[0], tuple):
                    # Range pattern (e.g., "0-2 years")
                    min_years = int(matches[0][0])
                    max_years = int(matches[0][1])
                    text = f"{min_years}-{max_years} years"
                else:
                    # Single number pattern (e.g., "2+ years")
                    min_years = int(matches[0])
                    max_years = min_years + 2
                    text = f"{min_years}+ years"
                
                is_fresher = min_years <= 2
                
                return {
                    "min_years": min_years,
                    "max_years": max_years,
                    "text": text,
                    "is_fresher_friendly": is_fresher,
                    "confidence": 0.9
                }
        
        # === Method 2: Look for keywords ===
        
        fresher_keywords = [
            "fresher", "freshers", "entry level", "entry-level",
            "junior", "graduate", "new grad", "recent graduate",
            "no experience", "0 years", "0-1 years", "0-2 years"
        ]
        
        senior_keywords = [
            "senior", "sr.", "lead", "manager", "director",
            "principal", "staff", "architect", "5+ years",
            "6+ years", "7+ years", "experienced"
        ]
        
        # Check for senior keywords first (disqualify)
        for keyword in senior_keywords:
            if keyword in page_text:
                return {
                    "min_years": 5,
                    "max_years": 10,
                    "text": f"Contains '{keyword}'",
                    "is_fresher_friendly": False,
                    "confidence": 0.8
                }
        
        # Check for fresher keywords
        for keyword in fresher_keywords:
            if keyword in page_text:
                return {
                    "min_years": 0,
                    "max_years": 2,
                    "text": f"Contains '{keyword}'",
                    "is_fresher_friendly": True,
                    "confidence": 0.7
                }
        
        # === Method 3: Default - assume fresher friendly if no clear indication ===
        return {
            "min_years": 0,
            "max_years": 3,
            "text": "No explicit experience requirement found",
            "is_fresher_friendly": True,
            "confidence": 0.5
        }
    
    def scrape_fresher_jobs(
        self,
        role: str,
        location: str = "remote",
        max_jobs: int = 50,
        max_experience_years: int = 2
    ) -> List[Dict]:
        """
        Main method: Scrape Wellfound for fresher jobs
        
        Args:
            role: Job search query
            location: Location filter
            max_jobs: Maximum jobs to check
            max_experience_years: Maximum years of experience (0-2 for freshers)
        
        Returns:
            List of fresher-friendly jobs
        """
        
        print("\n" + "="*70)
        print(f"  🎯 WELLFOUND FRESHER JOB SCRAPER")
        print("="*70)
        print(f"  Role: {role}")
        print(f"  Location: {location}")
        print(f"  Max Experience: {max_experience_years} years")
        print(f"  Max Jobs to Check: {max_jobs}")
        print("="*70)
        
        # Step 1 & 2: Start browser and login
        if not self.driver:
            self.start_browser()
        
        if not self.is_logged_in:
            if not self.login():
                print("[ERROR] Login failed. Exiting.")
                return []
        
        # Step 3: Navigate to job search (FIXED)
        if not self.navigate_to_jobs_search(role, location):
            print("[ERROR] Could not navigate to jobs page. Exiting.")
            return []
        
        # Step 4: Scroll to load jobs
        self.scroll_to_load_jobs(scrolls=10)
        
        # Step 5: Extract job URLs (FIXED)
        job_urls = self.extract_job_urls_from_page()
        
        if not job_urls:
            print("[ERROR] No job URLs found.")
            print("[INFO] This might mean:")
            print("  1. You need to complete Wellfound profile setup")
            print("  2. Wellfound changed their structure")
            print("  3. You're on a messaging/chat page instead of jobs")
            print("\n[TIP] Try manually navigating to wellfound.com/jobs in browser")
            return []
        
        # Step 6: Check each job for experience
        print("\n" + "="*70)
        print(f"  📋 CHECKING {min(len(job_urls), max_jobs)} JOBS FOR EXPERIENCE")
        print("="*70)
        
        fresher_jobs = []
        
        for i, job_url in enumerate(job_urls[:max_jobs], 1):
            print(f"\n[{i}/{min(len(job_urls), max_jobs)}] Checking job...")
            
            job_data = self.extract_experience_from_job(job_url)
            
            if job_data and job_data["is_fresher_friendly"]:
                if job_data["experience_min"] <= max_experience_years:
                    fresher_jobs.append(job_data)
                    print(f"[✓] Added to results ({len(fresher_jobs)} total)")
            
            # Small delay to avoid rate limiting
            time.sleep(2)
        
        print("\n" + "="*70)
        print(f"  ✅ SCRAPING COMPLETE")
        print("="*70)
        print(f"  Jobs Checked: {min(len(job_urls), max_jobs)}")
        print(f"  Fresher Jobs Found: {len(fresher_jobs)}")
        if job_urls:
            print(f"  Success Rate: {len(fresher_jobs)/min(len(job_urls), max_jobs)*100:.1f}%")
        print("="*70)
        
        return fresher_jobs
    
    def close(self):
        """Close browser"""
        if self.driver:
            self.driver.quit()
            print("\n[CLEANUP] Browser closed")


# ============================================================================
# USAGE EXAMPLE
# ============================================================================

def main():
    """Example usage"""
    
    # Initialize scraper (headless=False to see what's happening)
    scraper = WellfoundScraperV2(headless=False)
    
    try:
        # Scrape fresher jobs
        jobs = scraper.scrape_fresher_jobs(
            role="software engineer",
            location="remote",
            max_jobs=10,  # Start with 10 jobs
            max_experience_years=2  # 0-2 years = fresher
        )
        
        # Display results
        if jobs:
            print("\n" + "="*70)
            print("  🎉 FRESHER JOBS FOUND")
            print("="*70)
            
            for i, job in enumerate(jobs, 1):
                print(f"\n{i}. {job['title']}")
                print(f"   Company: {job['company']}")
                print(f"   Location: {job['location']}")
                print(f"   Experience: {job['experience_text']}")
                print(f"   Confidence: {job['confidence']*100:.0f}%")
                print(f"   Link: {job['apply_link']}")
        else:
            print("\n[INFO] No fresher jobs found matching criteria")
            print("[TIP] Check wellfound_jobs_page.html to see what page was scraped")
    
    finally:
        scraper.close()


if __name__ == "__main__":
    main()