"""
Quick test script for Wellfound scraper
Save this as: test_wellfound.py
"""

from wellfound_first_principles import WellfoundScraperV2
import json


def test_basic_scraping():
    """Test 1: Basic scraping with 5 jobs"""
    print("\n" + "="*70)
    print("TEST 1: Basic Scraping (5 jobs)")
    print("="*70)
    
    scraper = WellfoundScraperV2(headless=False)  # Set True to hide browser
    
    try:
        jobs = scraper.scrape_fresher_jobs(
            role="python developer",
            location="remote",
            max_jobs=5,  # Start small for testing
            max_experience_years=2
        )
        
        print(f"\n✓ Found {len(jobs)} fresher jobs")
        
        # Save to JSON
        with open("wellfound_jobs.json", "w") as f:
            json.dump(jobs, f, indent=2)
        print("✓ Saved to wellfound_jobs.json")
        
        return jobs
        
    finally:
        scraper.close()


def test_different_roles():
    """Test 2: Try different job roles"""
    print("\n" + "="*70)
    print("TEST 2: Multiple Roles")
    print("="*70)
    
    scraper = WellfoundScraperV2(headless=False)
    
    roles = [
        "frontend developer",
        "backend engineer",
        "full stack developer"
    ]
    
    all_jobs = []
    
    try:
        for role in roles:
            print(f"\n{'='*70}")
            print(f"Searching for: {role}")
            print(f"{'='*70}")
            
            jobs = scraper.scrape_fresher_jobs(
                role=role,
                location="remote",
                max_jobs=3,  # Check 3 per role
                max_experience_years=2
            )
            
            all_jobs.extend(jobs)
            print(f"\n✓ {role}: {len(jobs)} jobs")
        
        print(f"\n✓ Total: {len(all_jobs)} fresher jobs across all roles")
        
        return all_jobs
        
    finally:
        scraper.close()


def test_saved_session():
    """Test 3: Test if saved session works"""
    print("\n" + "="*70)
    print("TEST 3: Using Saved Session (should be instant)")
    print("="*70)
    
    scraper = WellfoundScraperV2(headless=True)  # Can use headless now
    
    try:
        jobs = scraper.scrape_fresher_jobs(
            role="software engineer",
            location="remote",
            max_jobs=3
        )
        
        print(f"\n✓ Session worked! Found {len(jobs)} jobs")
        return jobs
        
    finally:
        scraper.close()


def view_results():
    """View saved results"""
    try:
        with open("wellfound_jobs.json", "r") as f:
            jobs = json.load(f)
        
        print("\n" + "="*70)
        print(f"SAVED RESULTS: {len(jobs)} jobs")
        print("="*70)
        
        for i, job in enumerate(jobs, 1):
            print(f"\n{i}. {job['title']}")
            print(f"   Company: {job['company']}")
            print(f"   Experience: {job['experience_text']}")
            print(f"   Link: {job['apply_link']}")
    
    except FileNotFoundError:
        print("No saved results found. Run test_basic_scraping() first.")


if __name__ == "__main__":
    print("\n" + "="*70)
    print("WELLFOUND SCRAPER TEST SUITE")
    print("="*70)
    
    print("\nWhich test do you want to run?")
    print("1. Basic scraping (5 jobs) - First time use")
    print("2. Multiple roles (3 jobs each)")
    print("3. Test saved session (fast)")
    print("4. View saved results")
    print("\nChoice (1-4): ", end="")
    
    choice = input().strip()
    
    if choice == "1":
        test_basic_scraping()
    elif choice == "2":
        test_different_roles()
    elif choice == "3":
        test_saved_session()
    elif choice == "4":
        view_results()
    else:
        print("Invalid choice. Running basic test...")
        test_basic_scraping()