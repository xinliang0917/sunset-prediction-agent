# coding=utf-8
import json
from datetime import datetime
from sunset_predict_backend import SunsetPredictor  # 导入后端模块

def test_backend_predictions():
    """专门测试后端模块的功能"""
    print("--- 晚霞预测后端模块测试 ---")
    predictor = SunsetPredictor()
    
    test_cases = [
        ("上海", 31.23, 121.47, "2025-08-14"),
        ("北京", 39.91, 116.40, "2025-08-15"),
        ("伦敦", 51.51, -0.13, "2025-08-15")
    ]
    
    for name, lat, lon, date in test_cases:
        print(f"\n--- 正在测试: {name} - {date} ---")
        result = predictor.get_prediction(lat, lon, date)
        
        if "error" in result:
            print(f"测试失败: {result['error']}")
        else:
            print("测试成功！结果:")
            print(json.dumps(result, indent=2, ensure_ascii=False))

def main():
    """命令行交互界面（使用后端模块）"""
    predictor = SunsetPredictor()
    
    print("晚霞预测系统 (使用后端模块)")
    print("=" * 40)
    
    while True:
        date_str = input("请输入预测日期(YYYY-MM-DD，留空使用今天): ").strip()
        if not date_str:
            date_str = datetime.now().strftime("%Y-%m-%d")
            break
        try:
            datetime.strptime(date_str, "%Y-%m-%d")
            break
        except ValueError:
            print("日期格式不正确，请使用YYYY-MM-DD格式")
    
    while True:
        location_str = input("请输入经纬度(格式: 纬度,经度 例如: 39.977,116.381): ").strip()
        try:
            lat, lon = map(float, location_str.split(','))
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                break
            print("纬度应在-90到90之间，经度应在-180到180之间")
        except ValueError:
            print("输入格式不正确，请使用'纬度,经度'格式")
    
    print("\n正在获取预测数据...")
    result = predictor.get_prediction(lat, lon, date_str)
    
    print("\n预测结果:")
    print("=" * 40)
    if "error" in result:
        print(f"错误: {result['error']}")
    else:
        print(f"位置: {result['location']}")
        print(f"日期: {result['date']}")
        print(f"日落时间: {result['sunset_time']} ({result['timezone']})")
        print(f"云量(%): {result['cloud_cover']}")
        print(f"降水量(mm): {result['precipitation']}")
        print(f"晚霞概率(%): {result['sunset_probability']}")
        print(f"数据来源: {result['data_source']}")
    print("=" * 40)

if __name__ == "__main__":
    print("请选择运行模式:")
    print("1. 用户交互模式")
    print("2. 测试后端模块")
    choice = input("请输入选择 (1或2): ").strip()
    
    if choice == "2":
        test_backend_predictions()
    else:
        main()