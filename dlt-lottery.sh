#!/bin/bash
# 大乐透开奖查询工具
# 用法：./dlt-lottery.sh [期数，默认 50]

NUM_ISSUES=${1:-50}

echo "## 超级大乐透近 ${NUM_ISSUES} 期开奖结果"
echo ""
echo "| 期号 | 开奖日期 | 前区号码 | 后区号码 |"
echo "|------|----------|----------|----------|"

curl -sL --max-time 30 "https://data.17500.cn/dlt_desc.txt" 2>&1 | head -${NUM_ISSUES} | while IFS=' ' read -r issue date r1 r2 r3 r4 r5 b1 b2 rest; do
    if [[ -n "$issue" && -n "$date" ]]; then
        printf "| %s | %s | %s %s %s %s %s | %s %s |\n" "$issue" "$date" "$r1" "$r2" "$r3" "$r4" "$r5" "$b1" "$b2"
    fi
done

echo ""
echo "**数据来源：** [乐彩网](https://www.17500.cn/)"
echo ""
echo "**温馨提示：**"
echo "- 大乐透开奖时间：每周一、三、六 21:25"
echo "- 前区号码范围：01-35，后区号码范围：01-12"
echo "- 彩票有风险，购买需谨慎"
