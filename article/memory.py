import psutil,joblib,numpy as np,pandas as pd,sys,os
from time import perf_counter
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
proc=psutil.Process()
def rss():return proc.memory_info().rss
name=sys.argv[1]
df=pd.read_csv('windows.csv').query('source=="lab" and window=="1"')
before=rss();clf=joblib.load('results/'+name+'.joblib');clf.n_jobs=1
clf.predict(df[clf.feature_names_in_]);after=rss()
print(name,before,after,after-before)
