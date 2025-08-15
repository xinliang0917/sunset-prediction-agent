# coding=utf-8
import urllib.request
import urllib.error
import json
import time
from datetime import datetime, timedelta
from bs4 import BeautifulSoup

class SunsetPredictor:
    def __init__(self, delay=1):
        self.delay = delay
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }

    def fetch_web_data(self, url):
        try:
            print(f"请求网页: {url}")
            time.sleep(self.delay)
            req = urllib.request.Request(url, headers=self.headers)
            with urllib.request.urlopen(req, timeout=10) as response:
                if response.status == 200:
                    return response.read().decode('utf-8')
                return None
        except Exception as e:
            print(f"请求失败: {e}")
            return None

    def get_sunrise_sunset_time(self, lat, lon, date):
        """从sunrise-sunset.org API获取日落时间"""
        date_str = date.strftime('%Y-%m-%d')
        url = f"https://api.sunrise-sunset.org/json?lat={lat}&lng={lon}&date={date_str}&formatted=0"
        
        response = self.fetch_web_data(url)
        if not response:
            return None
            
        try:
            data = json.loads(response)
            if data['status'] == 'OK':
                sunset_str = data['results']['sunset']
                sunset_time = datetime.strptime(sunset_str, "%Y-%m-%dT%H:%M:%S%z").time()
                return sunset_time
        except Exception as e:
            print(f"解析日落时间失败: {e}")
        
        return None

    def get_weather_data(self, lat, lon, date):
        """从open-meteo获取天气数据"""
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        url += f"&daily=weathercode,precipitation_sum&start_date={date}&end_date={date}"
        
        response = self.fetch_web_data(url)
        if not response:
            return None
            
        try:
            data = json.loads(response)
            return {
                "weather_code": data['daily']['weathercode'][0],
                "precipitation": data['daily']['precipitation_sum'][0]
            }
        except Exception as e:
            print(f"解析天气数据失败: {e}")
            return None

    def estimate_sunset_quality(self, weather_data):
        if not weather_data:
            return 50
            
        weather_code = weather_data.get("weather_code")
        precipitation = weather_data.get("precipitation", 0)
        
        if precipitation > 2:
            return 20
        elif precipitation > 0:
            return 40
            
        if weather_code in [0, 1]:  # 晴天
            return 70
        elif weather_code in [2, 3]:  # 部分多云
            return 80
        else:  # 多云/阴天
            return 40

    def get_prediction(self, lat, lon, date_str):
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d").date()
            today = datetime.now().date()
            
            if date < today - timedelta(days=30) or date > today + timedelta(days=30):
                return {"error": "仅支持过去30天至未来30天的预测"}
                
            sunset_time = self.get_sunrise_sunset_time(lat, lon, date)
            if not sunset_time:
                return {"error": "无法获取日落时间"}
                
            weather_data = self.get_weather_data(lat, lon, date)
            probability = self.estimate_sunset_quality(weather_data)
            
            utc_offset = int(round(lon / 15))
            timezone_str = f"UTC+{utc_offset}" if utc_offset >= 0 else f"UTC{utc_offset}"
            
            return {
                "location": f"纬度: {lat}, 经度: {lon}",
                "date": date_str,
                "sunset_time": sunset_time.strftime("%H:%M"),
                "weather_code": weather_data.get("weather_code", "未知") if weather_data else "未知",
                "precipitation": weather_data.get("precipitation", 0) if weather_data else 0,
                "sunset_probability": probability,
                "data_source": "sunrise-sunset.org & open-meteo.com",
                "timezone": timezone_str
            }
            
        except ValueError:
            return {"error": "日期格式不正确，请使用YYYY-MM-DD格式"}
        except Exception as e:
            print(f"预测错误: {e}")
            return {"error": "预测过程中发生错误"}

def main():
    predictor = SunsetPredictor()
    print("晚霞预测系统")
    print("="*40)
    
    date_str = input("请输入日期(YYYY-MM-DD，留空使用今天): ").strip() or datetime.now().strftime("%Y-%m-%d")
    lat, lon = map(float, input("请输入经纬度(如: 39.91,116.40): ").split(','))
    
    result = predictor.get_prediction(lat, lon, date_str)
    
    print("\n预测结果:")
    print("="*40)
    if "error" in result:
        print(f"错误: {result['error']}")
    else:
        for k, v in result.items():
            print(f"{k}: {v}")
    print("="*40)

if __name__ == "__main__":
    main()