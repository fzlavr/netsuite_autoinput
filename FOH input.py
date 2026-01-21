from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.common.exceptions import TimeoutException
from selenium.webdriver.support import expected_conditions as EC
import pandas as pd
import time

# ==============================
# CONFIG
# ==============================
NETSUITE_URL = "https://system.netsuite.com/pages/customerlogin.jsp"
USERNAME = #YOURUSERNAME
PASSWORD = #YOURPASSWORD
ACCOUNT_SWITCH = #USERROLE
VERIFICATION_CODE = #IF ANY 2 FACTOR AUTHENTICATIONS
WORK_ORDER_EXCEL = #INPUT FILES
ROUTE_EXCEL = #INPUT FILES

# ==============================
# DRIVER SETUP
# ==============================
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")

driver = webdriver.Chrome(options=options)
# main_window = driver.current_window_handle
wait = WebDriverWait(driver, 30)

# ==============================
# LOGIN
# ==============================
driver.get(NETSUITE_URL)

wait.until(EC.presence_of_element_located((By.ID, "email"))).send_keys(USERNAME)
driver.find_element(By.ID, "password").send_keys(PASSWORD + Keys.ENTER)

wait.until(
    EC.element_to_be_clickable(
        (By.XPATH, f"//a[contains(@href,'{ACCOUNT_SWITCH}')]")
    )
).click()

verification_input = wait.until(
    EC.presence_of_element_located((By.XPATH, "//input[@type='tel' or @type='text']"))
)
verification_input.send_keys(VERIFICATION_CODE)
verification_input.send_keys(Keys.ENTER)

time.sleep(5)
print("✅ Login successful")

# ==============================
# READ EXCEL FILES
# ==============================
df_wo = pd.read_excel(WORK_ORDER_EXCEL)
df_route = pd.read_excel(ROUTE_EXCEL)

# ==============================
# MAIN LOOP
# ==============================
for wo in df_wo["work_order"]:

    wo = str(wo).strip()
    print(f"\n Processing Work Order: {wo}")

    main_window = driver.current_window_handle

    # ==============================
    # SEARCH WORK ORDER
    # ==============================
    search_input = wait.until(
        EC.presence_of_element_located((By.ID, "uif43_input"))
    )
    search_input.clear()
    search_input.send_keys(wo)
    search_input.send_keys(Keys.ENTER)

    wait.until(
        EC.element_to_be_clickable(
            (By.XPATH, f"//a[contains(@aria-label,'View null #{wo}')]")
        )
    ).click()

    time.sleep(2)
    # Open New Operation
    wait.until(EC.element_to_be_clickable((By.ID, "operationstxt"))).click()
    
    # ==============================
    # LOOP EACH ROUTE ROW (31 rows)
    # ==============================

    for index, row in df_route.iterrows():
    # for index, row in df_route.iloc[9:].iterrows():
        
        wait.until(EC.element_to_be_clickable((By.ID, "newoperation"))).click()

        print(f" Adding operation {index + 1}")
        
        # Switch to operation form
        wait.until(EC.number_of_windows_to_be(2))
        for w in driver.window_handles:
            if w not in [main_window]:
                driver.switch_to.window(w)

        # ==============================
        # FILL FORM
        # ==============================
        # wait.until(EC.presence_of_element_located((By.ID, "title_fs"))).clear()
        operation_name_input = wait.until(
            EC.presence_of_element_located(
                (
                    By.XPATH,
                    "//div[@data-nsps-label='Operation Name']//input"
                )
            )
        )
        operation_name_input.clear()
        operation_name_input.send_keys(str(row["Operation Name"]))

        # driver.find_element(By.ID, "title_fs").send_keys(str(row["Operation Name"]))
        # Operation Sequence
        operation_seq_input = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[@data-nsps-label='Operation Sequence']//input")
            )
        )
        operation_seq_input.clear()
        operation_seq_input.send_keys(str(row["Operation Sequence"]))

        # Setup Time = 0
        setup_time_input = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[@data-nsps-label='Setup Time (Min)']//input")
            )
        )
        setup_time_input.clear()
        setup_time_input.send_keys(str(0))

        # Run Rate = 0
        run_rate_input = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[@data-nsps-label='Run Rate (Min/Unit)']//input")
            )
        )
        run_rate_input.clear()
        run_rate_input.send_keys(str(0))

        # Manufacturing Cost Template
        cost_template_input = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[@data-nsps-label='Manufacturing Cost Template']//input")
            )
        )
        cost_template_input.clear()
        cost_template_input.send_keys(str(row["Cost Template"]))
        cost_template_input.send_keys(Keys.TAB)

        time.sleep(4)  # Wait for NS to process
        wait.until(EC.element_to_be_clickable((By.ID, "assigneestxt"))).click()
        # time.sleep(2)
                

        work_center_input = wait.until(
            EC.presence_of_element_located(
                (By.XPATH, "//div[@data-nsps-label='Manufacturing Work Center']//input")
            )
        )            

        work_center_input.clear()
        work_center_input.send_keys(str(row["Work Center"]))
        work_center_input.send_keys(Keys.TAB)
        
        # ==============================
        # SAVE
        # ==============================
        time.sleep(2)
        wait.until(
            EC.element_to_be_clickable(
                (By.ID, "spn_secondarymultibutton_submitter")
            )
        ).click()

        try:
            alert = WebDriverWait(driver, 5).until(EC.alert_is_present())
            print("⚠️ Browser alert detected, clicking OK")
            alert.accept()   # Click OK
        except TimeoutException:
            pass  # No browser alert 

        print(" 💾 Operation saved")

        time.sleep(3)

        driver.switch_to.window(main_window)

        time.sleep(1)

        # Close operation window
        # driver.close()
        # driver.switch_to.window(driver.window_handles[-1])

# Close work order window
driver.close()
driver.switch_to.window(main_window)

print("\n ALL WORK ORDERS & ROUTES COMPLETED")
