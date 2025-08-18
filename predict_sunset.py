# coding=utf-8
import urllib.request
import urllib.error
import json
import time
import pytz
from datetime import datetime, timedelta
from geopy.geocoders import Nominatim

class SunsetPredictor:
    def __init__(self, delay=1, max_retries=3):
        self.delay = delay
        self.max_retries = max_retries
        self.headers = {
            'User-Agent': 'SunsetPredictor/1.0'
        }
        self.geolocator = Nominatim(user_agent="sunset_predictor_app")

    def fetch_web_data(self, url):
        """请求网页数据，并处理重试机制"""
        for attempt in range(self.max_retries):
            try:
                print(f"请求数据: {url} (尝试 {attempt + 1}/{self.max_retries})")
                time.sleep(self.delay)
                req = urllib.request.Request(url, headers=self.headers)
                # 增加超时时间到25秒，并设置重试延迟策略
                with urllib.request.urlopen(req, timeout=25) as response:
                    if response.status == 200:
                        return response.read().decode('utf-8')
                    print(f"请求失败: 状态码 {response.status}")
                    return None
            except urllib.error.URLError as e:
                print(f"URL错误: {e.reason}")
            except urllib.error.HTTPError as e:
                print(f"HTTP错误: {e.code} - {e.reason}")
            except TimeoutError:
                print(f"请求超时: 无法在25秒内获取响应")
            except Exception as e:
                print(f"请求失败: {str(e)}")
            
            if attempt < self.max_retries - 1:
                # 指数退避重试策略: 每次重试增加1秒延迟
                sleep_time = 2 + attempt
                print(f"{sleep_time}秒后进行第{attempt + 2}次尝试...")
                time.sleep(sleep_time)
        
        print(f"在{self.max_retries}次尝试后仍无法获取数据")
        return None
        return None

    def get_sunrise_sunset_time(self, lat, lon, date):
        """获取日落时间（改进时区处理）"""
        date_str = date.strftime('%Y-%m-%d')
        print(f"请求日期: {date_str}")
        url = f"https://api.sunrise-sunset.org/json?lat={lat}&lng={lon}&date={date_str}&formatted=0"
        
        response = self.fetch_web_data(url)
        if not response:
            return None, None
            
        try:
            data = json.loads(response)
            if data['status'] == 'OK':
                sunset_str = data['results']['sunset']
                sunset_utc = datetime.strptime(sunset_str, "%Y-%m-%dT%H:%M:%S%z")
                
                # 获取实际时区（使用反向地理编码）
                location_info = self.geolocator.reverse(f"{lat}, {lon}", exactly_one=True)
                if location_info:
                    tz_info = location_info.raw.get('timezone', 'Asia/Shanghai')
                    utc_offset = datetime.now(pytz.timezone(tz_info)).utcoffset().total_seconds()/3600
                else:
                    # 默认中国时区
                    utc_offset = 8
                
                local_time = sunset_utc + timedelta(hours=utc_offset)
                return local_time.time(), f"UTC+{int(utc_offset)}"
        except Exception as e:
            print(f"解析日落时间失败: {e}")
        
        return None, None

    def get_weather_data(self, lat, lon, date):
        """获取天气数据（增加缓存机制）"""
        date_str = date.strftime('%Y-%m-%d')
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
        url += f"&daily=weathercode,precipitation_sum,windspeed_10m_max&start_date={date_str}&end_date={date_str}"
        
        response = self.fetch_web_data(url)
        if not response:
            return None
            
        try:
            data = json.loads(response)
            return {
                "weather_code": data['daily']['weathercode'][0],
                "precipitation": data['daily']['precipitation_sum'][0],
                "windspeed": data['daily']['windspeed_10m_max'][0]
            }
        except Exception as e:
            print(f"解析天气数据失败: {e}")
            return None

    def get_city_name(self, lat, lon):
        """根据经纬度获取城市名称，添加超时和重试机制"""
        max_retries = 3
        timeout = 5  # 设置5秒超时
        retry_delay = 2  # 重试间隔2秒

        for attempt in range(max_retries):
            try:
                # 添加超时参数
                location = self.geolocator.reverse(
                    f"{lat}, {lon}", 
                    exactly_one=True, 
                    language='zh',
                    timeout=timeout
                )
                if location:
                    address = location.raw.get('address', {})
                    return (address.get('city') or 
                            address.get('town') or 
                            address.get('village') or 
                            address.get('county') or 
                            "未知位置")
                else:
                    print(f"第{attempt+1}/{max_retries}次尝试: 未找到位置信息")
            except Exception as e:
                print(f"第{attempt+1}/{max_retries}次尝试获取城市名称失败: {e}")

            # 如果不是最后一次尝试，则等待后重试
            if attempt < max_retries - 1:
                time.sleep(retry_delay)

        return "未知位置"

    def format_prediction_result(self, result):
        """格式化预测结果"""
        if result.get("error"):
            return f"错误: {result['error']}"
        
        data = result["data_and_scores"]
        border = "=" * 40
        
        formatted = [
            "晚霞预测结果:",
            border,
            f"位置: {data['location']}",
            f"地区: {self.get_city_name(data['lat'], data['lon'])}",
            f"日期: {data['date']}",
            f"日落时间: {data['sunset_time']} ({data['timezone']})",
            f"天气状况: {self._get_weather_description(data['weather_code'])}",
            f"降水量: {data['precipitation']} mm",
            f"风速: {data['windspeed']} km/h",
            border,
            f"晚霞出现概率: {data['occurrence_probability']}%",
            f"晚霞质量评分: {data['quality_score']}/100",
            border,
            "详细说明:",
            result['sunset_description'],
            border,
            "拍摄指南:",
            result['photo_guide']
        ]
        return "\n".join(formatted)

    def _get_weather_description(self, code):
        """获取天气状况描述"""
        weather_map = {
            0: "晴朗",
            1: "大部分晴朗",
            2: "局部多云",
            3: "多云",
            45: "雾",
            48: "霜雾",
            51: "轻度毛毛雨",
            53: "中度毛毛雨",
            55: "密集毛毛雨",
            56: "轻度冻毛毛雨",
            57: "密集冻毛毛雨",
            61: "小雨",
            63: "中雨",
            65: "大雨",
            66: "冻雨",
            67: "大雨夹冰雹",
            71: "小雪",
            73: "中雪",
            75: "大雪",
            77: "冰雹",
            80: "小雨",
            81: "中雨",
            82: "暴雨",
            85: "小雪",
            86: "大雪",
            95: "雷暴",
            96: "雷暴伴轻度冰雹",
            99: "雷暴伴强冰雹"
        }
        return weather_map.get(code, f"未知天气代码({code})")

    def estimate_sunset_quality(self, weather_data):
        """估计晚霞质量"""
        if not weather_data:
            return 50, 50, "无法获取天气数据，晚霞质量无法准确评估"

        weather_code = weather_data['weather_code']
        precipitation = weather_data['precipitation']
        windspeed = weather_data['windspeed']

        # 基于天气代码评估
        if weather_code in [0, 1]:  # 晴朗或大部分晴朗
            prob = 90
            score = 90
            desc = "天气晴朗，非常适合观赏晚霞"
        elif weather_code in [2, 3]:  # 局部多云或多云
            prob = 75
            score = 80
            desc = "云层适中，可能会出现美丽的晚霞"
        elif weather_code in [45, 48]:  # 雾或霜雾
            prob = 30
            score = 40
            desc = "有雾，晚霞可能不明显"
        elif precipitation > 5:
            prob = 20
            score = 30
            desc = "降水较多，晚霞出现概率较低"
        elif windspeed > 20:
            prob = 40
            score = 50
            desc = "风速较大，可能影响晚霞观测"
        else:
            prob = 60
            score = 60
            desc = "天气条件一般，可能会有晚霞"

        return prob, score, desc

    def _generate_photo_guide(self, data):
        """生成针对性拍摄指南"""
        prob = data['occurrence_probability']
        score = data['quality_score']
        sunset_time = data['sunset_time']
        weather_code = data.get('weather_code')
        precipitation = data.get('precipitation', 0)
        windspeed = data.get('windspeed', 0)

        guide = []
        
        # 基础观测建议
        if prob > 70 and score > 70:
            guide.append(f"今天晚霞出现概率高（{prob}%），质量优秀（{score}/100），强烈建议观测！")
            guide.append(f"最佳观测时间：日落前30分钟至日落后15分钟（约{sunset_time}前至{sunset_time}后15分钟）")
            guide.append("推荐地点：视野开阔、无遮挡的高地或水域附近")
        elif prob > 50:
            guide.append(f"今天晚霞出现概率中等（{prob}%），质量尚可（{score}/100），值得观测。")
            guide.append(f"建议在{sunset_time}前15分钟到达观测点，准备好设备。")
        else:
            guide.append(f"今天晚霞出现概率较低（{prob}%），质量一般（{score}/100），可选择性观测。")
            guide.append("若选择观测，建议关注天空变化，随时准备拍摄。")
        
        # 天气针对性建议
        if weather_code in [0, 1]:  # 晴朗
            guide.append("天气晴朗，光线条件极佳，适合拍摄高质量晚霞。")
            guide.append("注意：强光可能导致相机测光不准，建议使用点测光模式。")
        elif weather_code in [2, 3]:  # 多云
            guide.append("云层较多，可能形成绚丽的彩云晚霞，但需注意云层变化。")
            guide.append("建议：云层移动较快时，准备连拍模式捕捉瞬间美景。")
        elif precipitation > 5:
            guide.append(f"有降水（{precipitation}mm），可能影响观测。")
            guide.append("建议：携带雨具保护设备，雨后天空可能出现彩虹与晚霞并存的美景。")
        elif windspeed > 15:
            guide.append(f"风速较大（{windspeed}km/h），可能导致云层快速移动。")
            guide.append("建议：使用更快的快门速度，或寻找避风处稳定设备。")
        
        # 设备设置建议
        guide.append("\n拍摄设置建议：")
        if score > 80:
            guide.append("1. 相机模式：手动模式(M)，光圈f/8-f/11，快门1/125s-1/500s")
            guide.append("2. ISO：100-400，保持低噪点")
            guide.append("3. 白平衡：日光模式或自定义白平衡，捕捉真实色彩")
        else:
            guide.append("1. 相机模式：光圈优先(Av/A)，光圈f/5.6-f/8")
            guide.append("2. ISO：自动，但建议不超过800")
            guide.append("3. 曝光补偿：根据实际情况调整，通常+0.3至+1.0EV")
        
        # 构图与创意建议
        guide.append("\n构图与创意建议：")
        guide.append("1. 使用三分法构图，将地平线放在画面下三分之一处")
        guide.append("2. 纳入前景元素（如树木、建筑、人物）增加画面层次感")
        guide.append("3. 尝试不同角度拍摄，如低角度仰拍或高角度俯拍")
        guide.append("4. 可使用渐变灰镜平衡天空与地面曝光")
        
        # 注意事项
        guide.append("\n注意事项：")
        guide.append("1. 使用三脚架稳定相机，避免模糊")
        guide.append("2. 提前到达观测点，预留时间设置设备")
        guide.append("3. 关注天气变化，确保人身安全")

        # 根据季节添加特定注意事项
        month = int(data['date_str'].split('-')[1])
        season = ''
        if month in [3,4,5]:
            season = '春季'
            guide.append("\n春季特别提示：")
            guide.append("- 春季天气多变，注意携带雨具")
            guide.append("- 花粉过敏者请做好防护措施")
            guide.append("- 昼夜温差较大，注意增减衣物")
        elif month in [6,7,8]:
            season = '夏季'
            guide.append("\n夏季特别提示：")
            guide.append("- 注意防晒，涂抹防晒霜并佩戴遮阳帽")
            guide.append("- 高温天气注意防暑降温，携带足够饮用水")
            guide.append("- 夏季蚊虫较多，注意防蚊虫叮咬")
            guide.append("- 雷雨天气注意防雷，避免在开阔地带停留")
        elif month in [9,10,11]:
            season = '秋季'
            guide.append("\n秋季特别提示：")
            guide.append("- 秋季天气干燥，注意补充水分")
            guide.append("- 昼夜温差大，注意携带保暖衣物")
            guide.append("- 秋风较大，注意固定摄影设备")
        else:
            season = '冬季'
            guide.append("\n冬季特别提示：")
            guide.append("- 注意保暖，穿戴足够的防寒衣物")
            guide.append("- 低温环境下，电池耗电较快，建议携带备用电池")
            guide.append("- 雨雪天气注意防滑，选择安全的观测位置")
            guide.append("- 镜头容易起雾，注意做好防雾措施")

        return "\n".join(guide)

    def get_prediction(self, lat, lon, date_str):
        """获取预测结果（改进版）"""
        try:
            date = datetime.strptime(date_str, "%Y-%m-%d").date()
            today = datetime.now().date()
            
            if date < today - timedelta(days=30) or date > today + timedelta(days=30):
                return {"error": "仅支持过去30天至未来30天的预测"}
                
            sunset_time, timezone = self.get_sunrise_sunset_time(lat, lon, date)
            if not sunset_time:
                return {"error": "无法获取日落时间"}
                
            weather_data = self.get_weather_data(lat, lon, date)
            prob, score, desc = self.estimate_sunset_quality(weather_data)
            
            city_name = self.get_city_name(lat, lon)
            location_str = f"{city_name} (纬度: {lat}, 经度: {lon})"
            
            return {
                "data_and_scores": {
                    "location": location_str,
                    "lat": lat, # Added lat and lon to data_and_scores
                    "lon": lon,
                    "date": date_str,
                    "sunset_time": sunset_time.strftime("%H:%M"),
                    "date_str": date_str,
                    "timezone": timezone,
                    "weather_code": weather_data.get("weather_code", "未知") if weather_data else "未知",
                    "precipitation": weather_data.get("precipitation", 0) if weather_data else 0,
                    "windspeed": weather_data.get("windspeed", 0) if weather_data else 0,
                    "occurrence_probability": prob,
                    "quality_score": score,
                    "data_source": "sunrise-sunset.org & open-meteo.com"
                },
                "sunset_description": desc,
                "photo_guide": self._generate_photo_guide({
                    "occurrence_probability": prob,
                    "quality_score": score,
                    "weather_code": weather_data.get("weather_code") if weather_data else None,
                    "precipitation": weather_data.get("precipitation") if weather_data else 0,
                    "windspeed": weather_data.get("windspeed") if weather_data else 0,
                    "sunset_time": sunset_time.strftime("%H:%M"),
                    "date_str": date_str
                })
            }
            
        except ValueError:
            return {"error": "日期格式不正确，请使用YYYY-MM-DD格式"}
        except Exception as e:
            print(f"预测错误: {e}")
            return {"error": f"预测过程中发生错误: {str(e)}"}

# 使用示例：支持命令行参数和交互式输入
if __name__ == "__main__":
    import argparse
    import sys
    
    # 解析命令行参数
    parser = argparse.ArgumentParser(description='预测指定日期和地点的晚霞情况')
    parser.add_argument('--lat', type=float, help='纬度')
    parser.add_argument('--lon', type=float, help='经度')
    parser.add_argument('--date', type=str, help='日期，格式为YYYY-MM-DD')
    args = parser.parse_args()
    
    # 如果缺少必要的命令行参数，则进入交互式输入模式
    if not all([args.lat, args.lon, args.date]):
        print("=== 晚霞预测工具 ===")
        print("请输入以下信息 (直接回车跳过将使用默认值)")
        
        # 获取用户输入，提供默认值
        try:
            lat = float(input("纬度 (默认: 25.2736): ") or "25.2736")
            lon = float(input("经度 (默认: 110.2900): ") or "110.2900")
            date = input("日期 (格式: YYYY-MM-DD, 默认: 今天): ") or datetime.now().strftime("%Y-%m-%d")
        except ValueError:
            print("输入格式错误，请重试。")
            sys.exit(1)
    else:
        lat = args.lat
        lon = args.lon
        date = args.date
    
    predictor = SunsetPredictor()
    result = predictor.get_prediction(lat, lon, date)
    print(predictor.format_prediction_result(result))