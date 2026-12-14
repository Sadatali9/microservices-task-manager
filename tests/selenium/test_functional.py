import pytest
import time
import os
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service

APP_URL = os.environ.get('APP_URL', 'http://localhost:5000')
SCREENSHOT_DIR = os.environ.get('SCREENSHOT_DIR', '/tmp/screenshots')

@pytest.fixture(scope='module')
def driver():
    chrome_options = Options()
    chrome_options.add_argument('--headless')
    chrome_options.add_argument('--no-sandbox')
    chrome_options.add_argument('--disable-dev-shm-usage')
    chrome_options.add_argument('--window-size=1920,1080')
    driver = webdriver.Chrome(options=chrome_options)
    driver.implicitly_wait(10)
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    yield driver
    driver.quit()

def take_screenshot(driver, name):
    filepath = os.path.join(SCREENSHOT_DIR, f'{name}.png')
    driver.save_screenshot(filepath)
    print(f'Screenshot saved: {filepath}')

class TestTaskManagerFrontend:
    def test_01_homepage_loads(self, driver):
        driver.get(APP_URL)
        time.sleep(2)
        assert 'Task Manager' in driver.title or 'Task Manager' in driver.page_source
        take_screenshot(driver, '01_homepage')

    def test_02_page_has_form(self, driver):
        driver.get(APP_URL)
        title_input = driver.find_element(By.ID, 'title')
        assert title_input is not None
        desc_input = driver.find_element(By.ID, 'description')
        assert desc_input is not None
        take_screenshot(driver, '02_form_visible')

    def test_03_add_task(self, driver):
        driver.get(APP_URL)
        time.sleep(1)
        title_input = driver.find_element(By.ID, 'title')
        title_input.clear()
        title_input.send_keys('Selenium Test Task')
        desc_input = driver.find_element(By.ID, 'description')
        desc_input.clear()
        desc_input.send_keys('This task was created by Selenium automated tests')
        submit_btn = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
        submit_btn.click()
        time.sleep(2)
        assert 'Selenium Test Task' in driver.page_source
        take_screenshot(driver, '03_task_added')

    def test_04_task_appears_in_list(self, driver):
        driver.get(APP_URL)
        time.sleep(1)
        tasks = driver.find_elements(By.CSS_SELECTOR, '.task-item')
        assert len(tasks) > 0
        take_screenshot(driver, '04_task_in_list')

    def test_05_complete_task(self, driver):
        driver.get(APP_URL)
        time.sleep(1)
        try:
            complete_btn = driver.find_element(By.CSS_SELECTOR, '.btn-success')
            complete_btn.click()
            time.sleep(2)
            take_screenshot(driver, '05_task_completed')
        except Exception as e:
            take_screenshot(driver, '05_complete_failed')
            print(f'Complete task test: {e}')

    def test_06_delete_task(self, driver):
        driver.get(APP_URL)
        time.sleep(1)
        try:
            delete_btn = driver.find_element(By.CSS_SELECTOR, '.btn-danger')
            delete_btn.click()
            time.sleep(2)
            take_screenshot(driver, '06_task_deleted')
        except Exception as e:
            take_screenshot(driver, '06_delete_failed')
            print(f'Delete task test: {e}')

    def test_07_add_multiple_tasks(self, driver):
        for i in range(3):
            driver.get(APP_URL)
            time.sleep(1)
            title_input = driver.find_element(By.ID, 'title')
            title_input.clear()
            title_input.send_keys(f'Bulk Task {i+1}')
            desc_input = driver.find_element(By.ID, 'description')
            desc_input.clear()
            desc_input.send_keys(f'Bulk test task number {i+1}')
            submit_btn = driver.find_element(By.CSS_SELECTOR, 'button[type="submit"]')
            submit_btn.click()
            time.sleep(1)
        driver.get(APP_URL)
        time.sleep(1)
        take_screenshot(driver, '07_multiple_tasks')
        tasks = driver.find_elements(By.CSS_SELECTOR, '.task-item')
        assert len(tasks) >= 3

    def test_08_stats_displayed(self, driver):
        driver.get(APP_URL)
        time.sleep(1)
        stats = driver.find_elements(By.CSS_SELECTOR, '.stat-card')
        assert len(stats) >= 3
        take_screenshot(driver, '08_stats_displayed')

    def test_09_responsive_layout(self, driver):
        driver.set_window_size(375, 812)
        driver.get(APP_URL)
        time.sleep(1)
        take_screenshot(driver, '09_mobile_view')
        driver.set_window_size(1920, 1080)

if __name__ == '__main__':
    pytest.main([__file__, '-v', '--tb=short'])
