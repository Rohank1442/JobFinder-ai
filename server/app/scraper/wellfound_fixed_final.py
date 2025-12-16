"""
Wellfound Scraper - Returns ALL jobs with experience text
No filtering, just raw data extraction
"""
import hashlib
import time
import pickle
import os
import re
import sys
from typing import List, Dict

current_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.abspath(os.path.join(current_dir, "../../"))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from app.db import models
from app.db.database import SessionLocal, engine

class WellfoundJobScraper:
    """
    Wellfound scraper - extracts all jobs with experience requirements
    """
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.driver = None
        self.cookies_file = "wellfound_session.pkl"
        self.is_logged_in = False
        
        print(f"[INIT] Wellfound Job Scraper initialized")
    
    def start_browser(self):
        """Start Chrome browser"""
        print("\n[STEP 1] Starting browser...")
        
        options = uc.ChromeOptions()
        
        if self.headless:
            options.add_argument("--headless=new")
        
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument("--no-sandbox")
        options.add_argument("--start-maximized")
        options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36")
        
        self.driver = uc.Chrome(options=options)
        print("[STEP 1] ✓ Browser started")
    
    def save_session(self):
        """Save login cookies"""
        try:
            cookies = self.driver.get_cookies()
            with open(self.cookies_file, "wb") as f:
                pickle.dump(cookies, f)
            print(f"[INFO] Session saved to {self.cookies_file}")
        except Exception as e:
            print(f"[ERROR] Could not save session: {e}")
    
    def load_session(self) -> bool:
        """Load saved session"""
        if not os.path.exists(self.cookies_file):
            print(f"[INFO] No saved session found")
            return False
        
        try:
            with open(self.cookies_file, "rb") as f:
                cookies = pickle.load(f)
            
            self.driver.get("https://wellfound.com")
            time.sleep(2)
            
            for cookie in cookies:
                try:
                    self.driver.add_cookie(cookie)
                except:
                    continue
            
            print(f"[INFO] Loaded saved session")
            return True
            
        except Exception as e:
            print(f"[ERROR] Failed to load session: {e}")
            return False
    
    def login(self, force_new_login: bool = False) -> bool:
        """Login to Wellfound with manual step"""
        print("\n[STEP 2] Logging in to Wellfound...")
        
        if not self.driver:
            self.start_browser()
        
        # Try saved session first (only if not forcing new login)
        if not force_new_login and self.load_session():
            # Verify session by going to jobs page
            self.driver.get("https://wellfound.com/jobs")
            time.sleep(3)
            
            # STRICT check: Look for profile/account indicators
            try:
                # If we can find profile link or messages, we're logged in
                profile_indicators = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/profile'], a[href*='/messages']")
                
                if profile_indicators:
                    print("[STEP 2] ✓ Logged in using saved session")
                    self.is_logged_in = True
                    return True
            except:
                pass
            
            print("[INFO] Session expired or invalid, need fresh login")
        
        # Manual login required
        print("\n" + "="*70)
        print("  🔐 MANUAL LOGIN REQUIRED")
        print("="*70)
        print()
        print("  Steps:")
        print("  1. A browser window will open to Wellfound login page")
        print("  2. Login with your Wellfound account (email + password)")
        print("  3. Wait until you see the JOBS PAGE (not login page)")
        print("  4. Come back to this terminal and press ENTER")
        print()
        print("  ⚠️  IMPORTANT: Do NOT press ENTER until you see job listings!")
        print()
        print("  Note: This is a ONE-TIME setup. Future runs will be automatic!")
        print("="*70)
        print()
        
        # Open login page
        self.driver.get("https://wellfound.com/login")
        time.sleep(3)
        
        input("  ⏸  Press ENTER after you've logged in and see jobs page... ")
        
        # Give user time to navigate
        time.sleep(2)
        
        # Don't automatically navigate - user should already be on jobs page
        current_url = self.driver.current_url
        
        # If user is still on login page, navigate to jobs
        if "/login" in current_url or "/signup" in current_url:
            print("[INFO] Still on login page, navigating to jobs...")
            self.driver.get("https://wellfound.com/jobs")
            time.sleep(3)
            current_url = self.driver.current_url
        
        # Verify login - check for profile/account elements
        try:
            profile_indicators = self.driver.find_elements(By.CSS_SELECTOR, "a[href*='/profile'], a[href*='/messages'], a[href*='/applications']")
            
            if profile_indicators and "/login" not in current_url:
                print("\n[STEP 2] ✓ Login successful!")
                self.save_session()
                self.is_logged_in = True
                return True
        except:
            pass
        
        # Final check - if we're on jobs page and not login page
        if "/jobs" in current_url and "/login" not in current_url:
            print("\n[STEP 2] ✓ Login successful!")
            self.save_session()
            self.is_logged_in = True
            return True
        
        print(f"\n[ERROR] Login verification failed")
        print(f"[ERROR] Current URL: {current_url}")
        print(f"[TIP] Make sure you:")
        print(f"  1. Entered correct email and password")
        print(f"  2. Completed any verification steps")
        print(f"  3. Saw the jobs page before pressing ENTER")
        return False
    
    def get_job_urls(self, role: str, max_scroll: int = 10) -> List[str]:
        """
        Get all job URLs from search page
        """
        print(f"\n[STEP 3] Searching for '{role}' jobs...")
        
        # Navigate to jobs page
        self.driver.get("https://wellfound.com/jobs")
        time.sleep(3)
        
        # Try to search for role
        try:
            search_box = self.driver.find_element(By.CSS_SELECTOR, "input[placeholder*='Search']")
            search_box.clear()
            search_box.send_keys(role)
            time.sleep(2)
            print(f"[STEP 3] Searched for '{role}'")
        except:
            print("[STEP 3] Using default job listings (search box not found)")
        
        # Scroll MORE to load MORE jobs (increased from 5 to 10)
        print(f"[STEP 3] Scrolling to load more jobs...")
        for i in range(max_scroll):
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(2)
            if (i + 1) % 3 == 0:
                print(f"  Scrolled {i + 1}/{max_scroll} times")
        
        # Extract job URLs
        print(f"[STEP 3] Extracting job URLs from page...")
        
        job_urls = []
        seen_urls = set()
        
        all_links = self.driver.find_elements(By.TAG_NAME, "a")
        
        for link in all_links:
            try:
                href = link.get_attribute("href")
                
                if not href:
                    continue
                
                # Match pattern: /jobs/XXXXXXX-job-title
                if "/jobs/" in href and href not in seen_urls:
                    # Exclude navigation pages
                    exclude = [
                        "/jobs/home", "/jobs/applications", "/jobs/messages",
                        "/jobs/on-demand", "/jobs/starred", "/jobs/hidden",
                        "/jobs/search", "/jobs?", "/jobs#"
                    ]
                    
                    if any(ex in href for ex in exclude):
                        continue
                    
                    # Check if it's a valid job URL (has number-title format)
                    if re.search(r'/jobs/\d+-', href):
                        clean_url = href.split("?")[0].split("#")[0]
                        seen_urls.add(clean_url)
                        job_urls.append(clean_url)
            
            except:
                continue
        
        print(f"[STEP 3] ✓ Found {len(job_urls)} job URLs")
        
        if job_urls:
            print(f"\n[DEBUG] Sample URLs:")
            for url in job_urls[:3]:
                print(f"  - {url}")
        else:
            print(f"\n[WARNING] No job URLs found!")
            print(f"[TIP] You might need to manually navigate to jobs page during login")
        
        return job_urls
    
    def extract_job_details(self, job_url: str) -> dict:
        """
        Extract job details from a Wellfound job page
        FIXED: Robust company extraction
        """
        try:
            # Open job page
            self.driver.get(job_url)
            time.sleep(3)

            body = self.driver.find_element(By.TAG_NAME, "body")
            page_text = body.text

            # ======================
            # Job Title
            # ======================
            title = "Unknown Title"
            try:
                title_el = self.driver.find_element(By.CSS_SELECTOR, "h1")
                title = title_el.text.strip()
            except:
                title = job_url.split("/")[-1].replace("-", " ").title()

            # ======================
            # Company (FIXED)
            # ======================
            company = ""

            # 1️⃣ Try DOM (best case)
            try:
                company_el = self.driver.find_element(
                    By.CSS_SELECTOR,
                    "a[href*='/company'], div[data-testid*='company'], span[data-testid*='company']"
                )
                company = company_el.text.strip()
            except:
                company = ""

            # 2️⃣ Fallback → parse from title
            if not company and " at " in title:
                company = title.split(" at ", 1)[1].strip()

            # 3️⃣ Final fallback
            if not company:
                company = "Unknown"

            # ======================
            # Location
            # ======================
            location = "Not specified"
            page_lower = page_text.lower()

            location_patterns = [
                "remote only", "remote", "hybrid", "onsite",
                "india", "bangalore", "bengaluru", "mumbai",
                "delhi", "pune", "hyderabad", "usa", "uk"
            ]

            for loc in location_patterns:
                if loc in page_lower:
                    location = loc.capitalize()
                    break

            # ======================
            # Salary
            # ======================
            salary = "Not disclosed"
            salary_patterns = [
                r'₹[\d,]+\s*-\s*₹[\d,]+',
                r'\$[\d,]+\s*-\s*\$[\d,]+',
                r'[\d,]+L\s*-\s*[\d,]+L'
            ]

            for pattern in salary_patterns:
                match = re.search(pattern, page_text)
                if match:
                    salary = match.group(0)
                    break

            # ======================
            # Experience (RAW)
            # ======================
            experience = self._extract_experience_text(page_text)

            job_data = {
                "title": title,
                "company": company,
                "location": location,
                "salary": salary,
                "experience": experience,
                "apply_link": job_url,
                "source": "Wellfound"
            }

            print(f"  ✓ {title}")
            print(f"    Company: {company}")
            print(f"    Experience: {experience}")

            return job_data

        except Exception as e:
            print(f"  ✗ Error scraping job: {e}")
            return None

    def _extract_experience_text(self, page_text: str) -> str:
        """
        Extract experience requirement as raw text
        Returns the actual text found, not a classification
        """
        page_lower = page_text.lower()
        
        # Try to find explicit experience mentions
        experience_patterns = [
            # Patterns with context
            (r'(\d+[-–+]\d*\s*years?\s*of\s*experience)', 1),
            (r'(\d+\+?\s*years?\s*of\s*experience)', 1),
            (r'(minimum\s*\d+\s*years?\s*experience)', 1),
            (r'(at\s*least\s*\d+\s*years?\s*experience)', 1),
            # Simple patterns
            (r'(\d+[-–]\d+\s*years?)', 1),
            (r'(\d+\+\s*years?)', 1),
            # Intern patterns
            (r'(intern(?:ship)?)', 1),
            (r'(trainee)', 1),
            # Keyword-based
            (r'(fresher)', 1),
            (r'(entry\s*level)', 1),
            (r'(junior)', 1),
            (r'(senior)', 1),
        ]
        
        # Try each pattern
        for pattern, group in experience_patterns:
            match = re.search(pattern, page_lower)
            if match:
                return match.group(group).strip()
        
        # Check for specific keywords
        if 'internship' in page_lower or 'intern' in page_lower:
            return "Internship"
        
        if 'fresher' in page_lower or 'entry level' in page_lower:
            return "Entry level/Fresher"
        
        if 'trainee' in page_lower:
            return "Trainee"
        
        if 'senior' in page_lower or 'experienced' in page_lower:
            return "Experienced role"
        
        # Default
        return "Not specified"
    
    def scrape_all_jobs(
        self,
        role: str,
        max_jobs: int = 20,
        force_new_login: bool = False,
        include_internships: bool = True
    ) -> List[Dict]:
        """
        Scrape ALL jobs - no filtering
        
        Args:
            role: Job search query
            max_jobs: Number of jobs to scrape
            force_new_login: Force manual login even if session exists
            include_internships: Also search for internship roles
        
        Returns:
            List of ALL jobs with experience data
        """
        print("\n" + "="*70)
        print(f"  🎯 WELLFOUND JOB SCRAPER")
        print("="*70)
        print(f"  Role: {role}")
        print(f"  Jobs to Scrape: {max_jobs}")
        print(f"  Include Internships: {include_internships}")
        print(f"  Mode: Extract ALL jobs (no filtering)")
        print("="*70)
        
        # Start browser and login
        if not self.driver:
            self.start_browser()
        
        if not self.is_logged_in:
            if not self.login(force_new_login=force_new_login):
                print("[ERROR] Login failed. Cannot proceed.")
                return []
        
        all_jobs = []
        
        # Search for main role
        job_urls = self.get_job_urls(role, max_scroll=10)
        
        # Also search for internship variant if enabled
        if include_internships:
            print(f"\n[INFO] Also searching for '{role} intern' jobs...")
            intern_urls = self.get_job_urls(f"{role} intern", max_scroll=5)
            job_urls.extend(intern_urls)
            
            # Remove duplicates
            job_urls = list(dict.fromkeys(job_urls))
            print(f"[INFO] Total unique URLs after adding internships: {len(job_urls)}")
        
        if not job_urls:
            print("[ERROR] No job URLs found")
            return []
        
        # Scrape each job
        print("\n" + "="*70)
        print(f"  📋 EXTRACTING JOB DETAILS")
        print("="*70)
        
        for i, job_url in enumerate(job_urls[:max_jobs], 1):
            print(f"\n[{i}/{min(len(job_urls), max_jobs)}]")
            
            job_data = self.extract_job_details(job_url)
            
            if job_data:
                all_jobs.append(job_data)
            
            # Delay to avoid rate limiting
            time.sleep(2)
        
        # Summary
        print("\n" + "="*70)
        print(f"  ✅ SCRAPING COMPLETE")
        print("="*70)
        print(f"  Total Jobs Extracted: {len(all_jobs)}")
        
        # Show breakdown by experience
        experience_breakdown = {}
        for job in all_jobs:
            exp = job['experience']
            experience_breakdown[exp] = experience_breakdown.get(exp, 0) + 1
        
        print(f"\n  📊 Experience Breakdown:")
        for exp, count in sorted(experience_breakdown.items(), key=lambda x: x[1], reverse=True):
            print(f"    - {exp}: {count} jobs")
        
        print("="*70)
        
        return all_jobs
    
    def close(self):
        """Close browser"""
        if self.driver:
            self.driver.quit()
            print("\n[CLEANUP] ✓ Browser closed")


# ============================================================================
# USAGE
# ============================================================================

def main():
    """Run scraper manually and save to Database"""
    
    # Initialize DB (Create table if it doesn't exist)
    models.Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    
    scraper = WellfoundJobScraper(headless=False)
    
    try:
        # 1. Scrape the data
        role_to_search = "software engineer"
        jobs = scraper.scrape_all_jobs(
            role=role_to_search,
            max_jobs=15,
            force_new_login=True 
        )
        
        # 2. Store in Database
        new_jobs_count = 0
        for job_data in jobs:
            # Create a unique hash to prevent duplicate entries
            unique_str = f"{job_data['title']}{job_data['company']}{job_data['apply_link']}"
            job_hash = hashlib.sha256(unique_str.encode()).hexdigest()
            
            # Check if it already exists in DB
            exists = db.query(models.Job).filter(models.Job.unique_hash == job_hash).first()
            
            if not exists:
                new_job = models.Job(
                    title=job_data["title"],
                    company=job_data["company"],
                    location=job_data["location"],
                    experience=job_data["experience"],
                    salary=job_data["salary"],
                    apply_link=job_data["apply_link"],
                    role=role_to_search,
                    unique_hash=job_hash,
                    source="Wellfound"
                )
                db.add(new_job)
                new_jobs_count += 1
        
        db.commit()
        print(f"\n[DB] Success! Added {new_jobs_count} new jobs to the database.")

    except Exception as e:
        print(f"[ERROR] Database save failed: {e}")
        db.rollback()
    finally:
        db.close()
        scraper.close()

def wellfound_fixed_final(role: str) -> List[Dict]:
    """
    This is the wrapper function the API calls.
    It initializes the class and runs the search.
    """
    scraper = WellfoundJobScraper(headless=True) # Set to False if you want to see it
    try:
        # We use max_jobs=10 for speed during testing
        return scraper.scrape_all_jobs(role=role, max_jobs=10)
    finally:
        scraper.close()

if __name__ == "__main__":
    main()