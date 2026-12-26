from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import Select
import requests
import unittest
from dotenv import load_dotenv
from os import getenv
from random import choice
from time import sleep
import json
import re
from random import choice
from random import random as rand
from io import BytesIO
from hashlib import sha256
import json
from selenium.common.exceptions import (
    NoSuchElementException,
    NoSuchFrameException,
    StaleElementReferenceException,
    TimeoutException,
    ElementNotInteractableException,
)
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC


class botFactory:
    def __init__(self):
        self.target = "https://www.play.wizard101.com/"
        load_dotenv()
        self.passd = getenv('passBot')

    def makeLogin(self, limit):
        with open("./nameFiles/first",'r',encoding='utf-8') as firstNameFile: firstNames = [i.strip() for i in firstNameFile.read().split()]
        with open("./nameFiles/last",'r',encoding='utf-8') as lastNameFile: lastNames = [i.strip() for i in lastNameFile.read().split()]
        userData = list()
        for i in range(limit):
            username = f'{choice(firstNames)}{choice(lastNames)}{round(rand()*1000)}'
            age = choice(range(6,12))
            if {'username': username, 'age': age} not in userData:
                userData.append({'username': username, 'age': age})
        return userData

    def inputData(self,userData,driver):
        driver.get(self.target)
        wait = WebDriverWait(driver, 10)
        p_select = wait.until(
            EC.element_to_be_clickable((By.CSS_SELECTOR, "p-select"))
        )
        p_select.click()
        option = wait.until(
            EC.element_to_be_clickable(
                (By.XPATH, f"//li[@role='option' and normalize-space()='{userData["age"]}']")
            )
        )
        option.click()
        usernameField = driver.find_element(By.ID, "reg-username")
        passField     = driver.find_element(By.ID, "reg-password").find_element(By.TAG_NAME, "input")
        passFieldConf = driver.find_element(By.ID, "reg-passwordAgain").find_element(By.TAG_NAME, "input")
        usernameField.send_keys(userData["username"])
        passField.send_keys(self.passd)
        passFieldConf.send_keys(self.passd)

    def pipeLine(self,limit):
        inputUserData = self.makeLogin(limit)
        outputUserData = list()
        driver = webdriver.Firefox()
        for user in inputUserData:
            try:
                self.inputData(user,driver)
                outputUserData.append(user)
            except TimeoutError:
                self.inputData(user,driver)
            except Exception as err:
                with open(f'userdata',"a",encoding='utf-8') as jsonfile: json.dump(outputUserData,jsonfile,indent='2')
                print(f'Error: {err}')
            finally:
                input("Press enter once the captcha is complete: ")
                with open(f'cookieFiles/{user["username"]}_cookies.json',"w",encoding='utf-8') as cookieFile: json.dump(driver.get_cookies(),cookieFile,indent=2)
                driver.delete_all_cookies()
            

        driver.quit()
        return outputUserData

class browserUI:
    def __init__(self):
        self.f_opt = FirefoxOptions()
        self.f_opt.add_argument("--headless")
        self.f_opt.add_argument("--window-size=1920,1080")
        load_dotenv()
        self.passd = getenv('passBot')
        with open('userData.json','r',encoding='utf-8') as userFile: self.userData = json.load(userFile)
        self.delim = "Correct|Incorrect"
        self.loginTarget = "https://www.wizard101.com/quiz/trivia/game/fun-trivia"
    def login(self, target, driver, user, detectCap=True,passwd=getenv('passBot')):
        driver.get(self.loginTarget)
        u_field = driver.find_element(By.ID, "loginUserName")
        p_field = driver.find_element(By.ID, "loginPassword")
        try:
            l_butt  = driver.find_element(By.CLASS_NAME, "wizardButtonInput")
        except:
            l_butt  = driver.find_element(By.CLASS_NAME, "override")
        u_field.send_keys(user)
        p_field.send_keys(passwd)
        l_butt.click()
        if detectCap: 
            while self.captcha_detection(driver,user): sleep(1)


    def _has_captcha_in_current_frame(self, driver) -> bool:
        for class_name in ("recaptcha-checkbox-border", "rc-imageselect", "g-recaptcha"):
            for el in driver.find_elements(By.CLASS_NAME, class_name):
                try:
                    if el.is_displayed():
                        return True
                except StaleElementReferenceException:
                    continue
        return False


    def _search_frames_recursive(self, driver, depth=0, max_depth=4) -> bool:
        if self._has_captcha_in_current_frame(driver):
            return True
        if depth >= max_depth:
            return False

        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        for idx in range(len(iframes)):
            try:
                current_iframes = driver.find_elements(By.TAG_NAME, "iframe")
                if idx >= len(current_iframes):
                    break
                driver.switch_to.frame(current_iframes[idx])
                if self._search_frames_recursive(driver, depth + 1, max_depth):
                    return True
                driver.switch_to.parent_frame()
            except (NoSuchFrameException, NoSuchElementException, StaleElementReferenceException):
                driver.switch_to.parent_frame()
                continue
        return False


    def captcha_detection(self, driver, user, timeout=10) -> bool:
        original_handle = driver.current_window_handle

        def check_all_windows(drv) -> bool:
            for handle in drv.window_handles:
                drv.switch_to.window(handle)
                drv.switch_to.default_content()
                if self._search_frames_recursive(drv):
                    return True
            return False

        try:
            found = WebDriverWait(driver, timeout, poll_frequency=0.5).until(check_all_windows)
            return bool(found)
        except TimeoutException:
            driver.switch_to.window(original_handle)
            driver.switch_to.default_content()
            with open(
                f"cookieFiles/{user}_cookies.json", "w", encoding="utf-8"
            ) as cookie_file:
                json.dump(driver.get_cookies(), cookie_file, indent=2)
            return False
        except Exception as err:
            print(f"WARNING: {err}")
            return False
        finally:
            if original_handle in driver.window_handles:
                driver.switch_to.window(original_handle)
            driver.switch_to.default_content()

    def secondPassLogic(self, driver, childList, user, sub_id, att=1, timeout=10):
        resp_dict = {}
        wait = WebDriverWait(driver, timeout)
        sleep(5)

        try:
            while True:
                try:
                    next_butt = driver.find_element(By.ID, "nextQuestion")
                except NoSuchElementException:
                    break

                an_el_list =  an_el_list = driver.find_elements(By.CLASS_NAME, "answer")
                question_text = self.resolveQuestion(driver)

                check_box = None
                answer_text = None
                match att:
                    case 1:
                        selected = choice(an_el_list)
                        check_box = selected.find_element(By.CLASS_NAME, "largecheckbox")
                        answer_text = selected.find_element(By.CLASS_NAME, "answerText").text.strip()
                    case x if x > 1:
                        candidates = childList.get(f"{sub_id}_{question_text}") or []
                        target = choice(candidates) if candidates else None
                        for an_el in an_el_list:
                            txt = an_el.find_element(By.CLASS_NAME, "answerText").text.strip()
                            if txt == target:
                                check_box = an_el.find_element(By.CLASS_NAME, "largecheckbox")
                                answer_text = txt
                                break
                        if check_box is None:
                            fallback = choice(an_el_list)
                            check_box = fallback.find_element(By.CLASS_NAME, "largecheckbox")
                            answer_text = fallback.find_element(By.CLASS_NAME, "answerText").text.strip()

                check_box.click()
                resp_dict[question_text] = {"resp": answer_text, "valid": 0}

                wait.until(EC.element_to_be_clickable(next_butt)).click()
                sleep(5)

            sleep(5)
            driver.find_element(By.CLASS_NAME, "kiaccountsbuttonblue").click()
            while self.captcha_detection(driver, user):
                sleep(1)
        except (NoSuchElementException, TimeoutException):
            pass
        finally:
            soup = BeautifulSoup(driver.page_source, "html.parser")
            answer_container = soup.find(id="quizResults")
            if answer_container:
                for div in answer_container.find_all(recursive=False):
                    text = div.get_text(" ", strip=True)
                    if not text or text == "QUIZ CORRECT ANSWERS" or "Answer:" not in text:
                        continue

                    q_resp = text.split("Answer:", 1)
                    img = div.find("img")
                    if img and img.get("src"):
                        headers = {"User-Agent": "Mozilla/5.0"}
                        image_wb = requests.get(img["src"], headers=headers, timeout=10).content
                        q_text = sha256(image_wb).hexdigest()
                    else:
                        q_text_pt = q_resp[0][4:].strip()
                        q_text = sha256(q_text_pt.encode("utf-8")).hexdigest()

                    q_resp_val = q_resp[1].split()[-1]
                    val = 1 if q_resp_val == "Correct!" else 0
                    if q_text in resp_dict:
                        resp_dict[q_text]["valid"] = val

        return resp_dict
    def resolveQuestion(self,driver):
        try: ##converted from webcrawler for consistancy
            container = driver.find_element(By.CLASS_NAME, "darkerparchment_content")
            image_el_src = container.find_element(By.TAG_NAME, "img").get_attribute("src") ##absolute path is in src
            headers = {"User-Agent": "Mozilla/5.0"}
            image_wb = requests.get(image_el_src,headers=headers,timeout=10).content
            q_el = sha256(image_wb).hexdigest()
        except:
            q_el_pt = driver.find_element(By.CLASS_NAME, "quizQuestion").text
            q_el = sha256(q_el_pt.encode('utf-8')).hexdigest()
        return q_el

    def take_quiz(self,target,driver,attempt,parentList,user,subset_id):
        driver.get(target)
        childList = parentList.copy()
        try:
            resp_dict = self.secondPassLogic(driver,childList,user,subset_id,attempt)
            for key in resp_dict:
                if resp_dict[key]["valid"] == 0:
                    try:
                        childList[f"{subset_id}_{key}"].remove(resp_dict[key]["resp"])
                    except:
                        print("WARNING: Element could not be found")
                elif resp_dict[key]["valid"] == 1:
                    childList[f"{subset_id}_{key}"] = [resp_dict[key]["resp"]]
                else:
                    raise KeyError
        except ElementNotInteractableException:
            return 0
        except Exception as err:
            return 0

        return childList
    def loadCookies(self,driver,user):
        with open(f'./cookieFiles/{user}_cookies.json','r',encoding='utf-8') as cookieFile: cookies = json.load(cookieFile)
        domain = driver.execute_script("return window.location.hostname;")
        for cookie in cookies:
            if "expiry" in cookie: del cookie["expiry"]
            if "sameSite" in cookie: del cookie["sameSite"]
            if cookie['domain'] == str(domain): driver.add_cookie(cookie)

    def getAnswers(self,target,parentData,subset_id):
        childData = parentData.copy()
        att = 1
        driver = webdriver.Firefox()
        for user in self.userData:
            if not all(len(an_el) == 1 for an_el in childData.values()):
                self.login(target,driver,user['username'])
                self.loadCookies(driver,user['username'])
                driver.refresh()
                results = self.take_quiz(target,driver,att,childData,user['username'],subset_id)
                driver.delete_all_cookies()
                driver.refresh()
                if results != 0:
                    childData = results.copy()
                    att += 1
            else:
                driver.quit()  
                return childData
        return childData

    def get_balence(self,driver) -> int:
        try:
            try:
                driver.get("https://www.wizard101.com/user/kiaccounts/summary/game?context=am")
                cContainer = driver.find_element(By.CLASS_NAME, "crownsColumnTable")
                bal = cContainer.text.strip()
            except Exception as err:
                print("WARNING: Could not return account balence")
                bal = 0
            return bal
        except Exception as err:
            print(f"WARNING: {err}")
            return 0

    def get_statistics(self) -> list:
        driver = webdriver.Firefox(options=self.f_opt)
        response = list()
        userData = [i for i in self.userData if i["username"] != getenv("user")]
        userData.append({"username": getenv("user")})
        try:
            for user in userData:
                if user in self.userData:
                    self.login(None, driver, user["username"],detectCap=False,passwd=self.passd)
                else:
                    self.login(None,driver,user["username"],detectCap=False,passwd=getenv("pass"))
                if self.captcha_detection(driver,user["username"],timeout=1):
                    print(f"WARNING: Failed to return statistics for user {user["username"]}. Capcha detected.")
                else:
                    user["bal"] = self.get_balence(driver)
                    response.append(user)
                driver.delete_all_cookies()
                driver.refresh()
            
        except:
            print("WARNING: Could not retrieve statistics")
            response = []
        return response




class test_browserUI(unittest.TestCase):
    def test_makeLogin(self):
        fact = botFactory()
        info = fact.makeLogin(1000)
    def test_inputData(self):
        fact = botFactory()
        driver = webdriver.Firefox()
        userData = {'username': 'MELINDAZHOU587', 'age': 9}
        fact.inputData(driver,userData)
    def test_pipeLine(self):
        fact = botFactory()
        limit = 1
        userdata = fact.pipeLine(limit)
        with open("userData.json",'w',encoding='utf=8') as userDataFile: json.dump(userdata,userDataFile,indent=2)
    def test_login(self):
        brow = browserUI()
        user = getenv("userNames").split(',')[0]
        driver = webdriver.Firefox()
        target = "https://www.wizard101.com/quiz/trivia/game/fun-trivia"
        brow.login(target,driver,user)
        driver.quit()
    def test_firstPassLogic(self):
        brow = browserUI()
        user = getenv("userNames").split(',')[0]
        driver = webdriver.Firefox()
        target = "https://www.wizard101.com/quiz/trivia/game/fun-trivia"
        target2 = "https://www.wizard101.com/quiz/trivia/game/animated-film-oscar-winners-trivia"
        brow.login(target,driver,user)
        driver.get(target2)
        brow.firstPassLogic(driver)
        driver.quit()
    def test_secondPassLogic(self):
        brow = browserUI()
        user = getenv("userNames").split(',')[0]
        driver = webdriver.Firefox()
        target = "https://www.wizard101.com/quiz/trivia/game/fun-trivia"
        target2 = "https://www.wizard101.com/quiz/trivia/game/texas-facts-trivia"
        brow.login(target,driver,user)
        driver.get(target2)
        with open("parentData.json","r") as infile:
            data = json.load(infile)
        brow.secondPassLogic(driver,data[target2.split('/')[-1]],user)
        driver.quit()
    def test_take_quiz(self):
        with open("parentData.json","r") as infile: parentList = json.load(infile)
        user = getenv("userNames").split(',')[0]
        with open(f"{user}_cookies.json","r") as cookieFile: cookies = json.load(cookieFile)
        brow = browserUI()
        driver = webdriver.Firefox()
        target = "https://www.wizard101.com/quiz/trivia/game/fun-trivia"
        brow.login(target,driver,user)
        for cookie in cookies:
            del cookie["sameSite"]
            driver.add_cookie(cookie)
        target2 = "https://www.wizard101.com/quiz/trivia/game/horse-trivia"
        brow.take_quiz(target2,driver,1,parentList,user)
        driver.quit()
    def test_getAnswers(self):
        brow = browserUI()
        target = "https://www.wizard101.com/quiz/trivia/game/horse-trivia"
        with open("parentData.json","r") as parentFile: childData = json.load(parentFile).copy()[target.split('/')[-1]]
        an = brow.getAnswers(target,childData)
        with open("answerData_test.json","w",encoding='utf-8') as answerFile: json.dump(an,answerFile,indent=2)