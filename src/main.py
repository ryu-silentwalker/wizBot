import json
import browserUI
import webcrawler
import sys
import dotenv
import os
import sqlite3
import pickle
import unittest
from contextlib import closing
from hashlib import sha256
from dataclasses import dataclass, InitVar, field
from pathlib import Path
from selenium import webdriver
from dotenv import load_dotenv
from os import getenv

@dataclass
class store:
    name: str
    chunk_size: int = 5
    current: dict = field(init=False)
    childData: dict = field(init=False)
    def __post_init__(self) -> None:
        if not(Path(f"src/{self.name}").is_file()):
            with open(f'src/{self.name}',"wb") as pickleWrapper:
                pickle.dump({},pickleWrapper)
        if self.name != None:
            try:
                with open(f"src/{self.name}","rb") as pickleWrapper:
                    self.current = pickle.load(pickleWrapper)
            except Exception as err:
                raise FileNotFoundError(err)
        else:
            raise ValueError("Unable to load pickle file")
    def update_store(self,childData):
        keys = list(childData.items())
        for i in range(0,len(keys), self.chunk_size):
            chunk = keys[i:i + self.chunk_size]
            self.current.update(chunk)
        with open(f'src/{self.name}',"wb") as pickleWrapper:
            pickle.dump(self.current,pickleWrapper)
    def init_store(self) -> None:
        if self.name != None:
            try:
                with open(f'src/{self.name}',"wb") as pickleWrapper:
                    pickle.dump({},pickleWrapper)
            except:
                raise NotImplementedError("could not open file path")
        else:
            raise ValueError("file not named")
    def load_store(self) -> dict:
        if self.name != None and Path(f"src/{self.name}").is_file():
            with open(f'src/{self.name}','rb') as pickleWrapper:
                dataB = pickle.load(pickleWrapper)
            return dataB
        else:
            raise FileNotFoundError("could not locate file")
    def refresh(self) -> None:
        if self.name != None and Path(f"src/{self.name}").is_file():
            with open(f'src/{self.name}','rb') as pickleWrapper:
                self.current.update(pickle.load(pickleWrapper))
        else:
            raise FileNotFoundError("could not locate file")


class store_test(unittest.TestCase):
    def test_update_store(self):
        storeName = "testDB.pkl"
        testDB = store(storeName)
        dataT = {'test':['test'],'test1':['test'],'test2':['test']}
        testDB.update_store(dataT)
        with open(f'src/{storeName}','rb') as pickleWrapper:
            dataB = pickle.load(pickleWrapper)
        Path(f'src/{storeName}').unlink(missing_ok=True) #cleanup
        self.assertDictEqual(dataB,dataT)
    def test_load_store(self):
        storeName = "testDB.pkl"
        chunk_size = 5
        current = dict()
        testDB = store(storeName)
        dataT = {'test':['test'],'test1':['test'],'test2':['test']}
        keys = list(dataT.items())
        for i in range(0,len(keys), chunk_size):
            chunk = keys[i:i + chunk_size]
            current.update(chunk)
        with open(f'src/{storeName}',"wb") as pickleWrapper:
            pickle.dump(current,pickleWrapper)
        dataB = testDB.load_store()
        Path(f'src/{storeName}').unlink(missing_ok=True) #cleanup
        self.assertDictEqual(dataB,dataT)
    def test_init_store(self):
        storeName = "testDB.pkl"
        testDB = store(storeName)
        testDB.init_store()
        with open(f'src/{storeName}','rb') as pickleWrapper:
            dataB = pickle.load(pickleWrapper)
        Path(f'src/{storeName}').unlink(missing_ok=True) #cleanup
        self.assertDictEqual(dataB,{})


@dataclass
class dataTransform:
    def validate(self,data) -> bool:
        return all(len(val) == 1 for val in data.values())
    def right_join(self,ldata,rdata,chunk_size=5) -> dict:
        keys = list(rdata.items())
        joinData = ldata.copy()
        for i in range(0,len(keys), chunk_size):
            chunk = keys[i:i + chunk_size]
            joinData.update(chunk)
        return joinData
    def joinLesser(self,parentData,childData) -> dict:
        if parentData != None:
            joinData = parentData.copy()
            for data in childData:
                if ((parentData.get(data,None) == None or len(childData[data]) < len(parentData.get(data,None)))):
                    joinData[data] = childData[data]
        else:
            joinData = childData.copy
        return joinData
    def createSubset(self,parentData,sub) -> dict:
        if parentData != None and parentData != {}:
            subData = dict()
            for data in parentData:
                if data.split('_')[0] == sub:
                    subData[data] = parentData[data]
        return subData
    def strToSha(self,string) -> str:
        return sha256(str(string).encode('utf-8')).hexdigest()
    def strToByte(self,string) -> str:
        return str(string).encode('utf-8')


class dataTransform_test(unittest.TestCase):
    def test_validate(self):
        dataT = {'test':['test'],'test1':['test'],'test2':['test']}
        respT = dataTransform().validate(dataT)
        dataF = {'test':['test','test1'],'test1':['test'],'test2':['test',]}
        respF = dataTransform().validate(dataF)
        self.assertEqual(respT,True)
        self.assertEqual(respF,False)
    def test_joinLesser(self):
        childData = {'test':['test'],'test1':['test'],'test2':['test']}
        parentData = {'test':['test','test1'],'test1':['test'],'test2':['test',]}
        joinDataT = dataTransform().joinLesser(parentData,childData)
        del childData['test']
        joinDataF = dataTransform().joinLesser(parentData, childData)
        test = lambda data: all(len(val) == 1 for val in data.values())
        self.assertTrue(test(joinDataT))
        self.assertFalse(test(joinDataF))
    def test_createSubset(self):
        testData = {'1_test1':'test1_subset1','1_test2':'test2_subset1','2_test1':'test1_subset2','2_test2':'test2_subset2'}
        subset1 = dataTransform().createSubset(testData,'1')
        subset1Validate = {'1_test1':'test1_subset1','1_test2':'test2_subset1'}
        self.assertEqual(subset1,subset1Validate)
        subset2 = dataTransform().createSubset(testData,'2')
        subset2Validate = {'2_test1':'test1_subset2','2_test2':'test2_subset2'}
        self.assertEqual(subset2,subset2Validate)
        self.assertIsNot(subset1,subset2)
    def test_strToSha(self):
        testString = 'testSting'
        validate = '800ece50ded28f34973f5748ec7136e1d1c37eb211c13eb2a0d3478fee3255b9'
        shaString = dataTransform().strToSha(testString)
        self.assertEqual(shaString,validate)



class clInterface:
    def __init__(self):
        self.cWidth = os.get_terminal_size().columns
    def update_progress_validation(self,data) -> None:
        msg = f'Collecting answers:  Total responses: {len(data.items())}  Validated responses:{len([i for i in data.values() if len(i) == 1])}'
        print(msg.ljust(self.cWidth),end="\r",flush=True)
    def display_bal(self,stat_list) -> None:
        headerRow= ["user","balance"]
        print("{:<20} {:<20}".format(*headerRow))
        for line in stat_list:
            if line["username"] != getenv('user'):
                lineP = [line["username"],line["bal"]]
            else:
                lineP = [f"**{line["username"]}**",line["bal"]]
            print("{:<20} {:<20}".format(*lineP))

def main(argv):
    if len(argv) == 1 or (argv[1] not in ['-get','-validate','-stats','-post']):
        unittest.main()
    else:
        handler, runCase, target, limit , dataBase = argv
        cl = clInterface()
        dataStore = store(dataBase,5)
        crawler = webcrawler.webscraper()
        trans = dataTransform()
        brow = browserUI.browserUI()
        match runCase:
            case '-get':
                try:
                    parentData = dataStore.current
                    cl.update_progress_validation(parentData)
                    childData = crawler.scrape(target,limit,parentData)
                    dataStore.refresh()
                    joinData = trans.joinLesser(parentData,childData)
                    cl.update_progress_validation(joinData)
                    dataStore.update_store(joinData)
                    dataStore.refresh()
                    parentData = dataStore.current
                    cl.update_progress_validation(parentData)
                    return 1
                except Exception as err:
                    raise RuntimeError(err)
            case '-validate':
                try:
                    parentData = dataStore.current
                    cl.update_progress_validation(parentData)
                    current_quizes = crawler.scrapeAvailableQuizes(target)
                    for quiz in current_quizes:
                        subset_id = trans.strToSha(quiz.split('/')[-1])
                        subset = trans.createSubset(parentData,subset_id)
                        processed_subset = brow.getAnswers(quiz,subset,subset_id)
                        print(f'Subset {subset_id} processed')
                        cl.update_progress_validation(processed_subset)
                        joinData = trans.joinLesser(parentData,processed_subset)
                        if not trans.validate(processed_subset): print(f'WARNING: data could not be verified')
                        dataStore.update_store(joinData)
                        dataStore.refresh()
                    return 1
                except Exception as err:
                    raise RuntimeError(err)
            case '-stats':
                try:
                    stat_list = brow.get_statistics()
                    cl.display_bal(stat_list)
                except Exception as err:
                    print(f"WARNING: {err}")
            case '-post':
                try:
                    load_dotenv()
                    user = getenv("user")
                    driver = webdriver.Firefox()
                    parentData = dataStore.current
                    goldData = dict()
                    validated_subsets = list()
                    current_quizes = crawler.scrapeAvailableQuizes(target)
                    for quiz in current_quizes:
                        subset_id = trans.strToSha(quiz.split('/')[-1])
                        subset = trans.createSubset(parentData,subset_id)
                        if trans.validate(subset):
                            joinData = trans.right_join(goldData,subset)
                            validated_subsets.append(subset_id)
                        goldData.update(joinData)
                    if trans.validate(goldData):
                        validated_quizes = [i for i in current_quizes if trans.strToSha(i.split('/')[-1]) in validated_subsets]
                        print(f'Taking {len(validated_quizes)} validated quizes of {len(current_quizes)} available...')
                        brow.login(None,driver,user,passwd=getenv("pass"))
                        brow.loadCookies(driver,user)
                        for quiz in validated_quizes:
                            try:
                                subset_id = trans.strToSha(quiz.split('/')[-1])
                                print(f"starting {subset_id}")
                                subset = trans.createSubset(goldData,subset_id)
                                brow.take_quiz(quiz,driver,2,goldData,user,subset_id)
                                print(f"processed {subset_id}")
                            except TimeoutError:
                                print(f"WARNING: Already processed {subset_id}")
                            except Exception as err:
                                print(f"WARNING: failed to process {subset_id}")
                        return 1
                    else:
                        print(f"WARNING: Could not validate data")
                        raise KeyError
                        
                except Exception as err:
                    print(f"FAILED TO POST: {err}")




            case _:
                print('hello')
                return 0
class main_test(unittest.TestCase):
    def test_main_get(self):
        argv = ['python','-get','https://www.wizard101.com/quiz/trivia/game/fun-trivia','100',"testDB_01.pkl"]
        resp = main(argv)
        assert resp == 1
    def test_main_validate(self):
        argv = ['python','-validate','https://www.wizard101.com/quiz/trivia/game/fun-trivia','100',"testDB_01.pkl"]
        resp = main(argv)
        assert resp == 1
    def test_main_stats(self):
        argv = ['python','-stats','https://www.wizard101.com/quiz/trivia/game/fun-trivia','100',"testDB.pkl"]
        resp = main(argv)
        #assert resp == 1
    def test_main_post(self):
        argv = ['python','-post','https://www.wizard101.com/quiz/trivia/game/fun-trivia','100',"testDB_01.pkl"]
        resp = main(argv)
        assert resp == 1
unittest.main()
                    
