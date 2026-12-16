# 经营数据洞察看板 · Streamlit Dashboard

一个开箱即用的经营数据分析看板：销售额 / 订单 / 客单价 / 毛利率 / 新客占比五大核心指标，
配合月度趋势、渠道对比、区域与品类结构、星期热力图和明细导出。

## 功能

- **五个核心 KPI**：销售额、订单量、客单价、毛利率、新客占比，自动与上一周期对比
- **筛选联动**：统计区间、大区、品类、渠道、趋势粒度（日 / 周 / 月）实时联动所有图表
- **四个页签**：总览、趋势分析、区域与品类、明细数据
- **九张图**：月度销售额与毛利、品类结构环形图、渠道对比、趋势 + 移动平均、月度环比、
  星期 × 月份热力图、大区销售额与毛利率双轴图、品类 × 大区百分比堆叠、订单量-客单价气泡图
- **数据可替换**：侧边栏可直接上传同结构 CSV / Excel，或导出当前筛选结果为 CSV

## 页面

| 页签 | 内容 |
| --- | --- |
| 总览 | KPI 卡片、月度销售额与毛利、品类结构、渠道对比、关键指标概览 |
| 趋势分析 | 销售额趋势与移动平均、月度环比、星期 × 月份热力图 |
| 区域与品类 | 大区销售额与毛利率、品类 × 大区占比、订单-客单价气泡分布 |
| 明细数据 | 品类汇总表（带毛利率进度条）、明细记录、CSV 导出 |

## 项目结构

```
.
├── app.py                            # 应用主体
├── requirements.txt                  # 依赖
├── data/sales_sample.csv.gz          # 内置示例数据（gzip 压缩，pandas 自动解压）
├── scripts/generate_sample_data.py   # 示例数据生成脚本
└── .streamlit/config.toml            # 主题与服务器配置
```

## 本地运行（PyCharm）

1. 用 PyCharm 打开本项目文件夹，新建虚拟环境解释器（Python 3.10+）。
2. 在 PyCharm 的 Terminal 里安装依赖：

   ```bash
   pip install -r requirements.txt
   ```

3. 新建一个 **Python** 运行配置，反而更推荐直接用 Streamlit 运行配置：
   - Run → Edit Configurations → `+` → **Python**
   - Module name 填 `streamlit`，Parameters 填 `run app.py`
   - Working directory 选项目根目录

   或者直接在 Terminal 执行：

   ```bash
   streamlit run app.py
   ```

4. 浏览器会自动打开 `http://localhost:8501`。

## 数据字段

上传自定义数据时，CSV / Excel 需包含以下列：

| 字段 | 含义 | 类型 |
| --- | --- | --- |
| `date` | 日期 | YYYY-MM-DD |
| `region` | 大区 | 文本 |
| `category` | 品类 | 文本 |
| `channel` | 渠道 | 文本 |
| `orders` | 订单量 | 整数 |
| `revenue` | 销售额 | 数值 |
| `cost` | 成本 | 数值 |
| `new_customers` | 新客数 | 整数 |

## 部署到 Streamlit Community Cloud

1. 把本仓库推送到 GitHub（public 仓库）。
2. 打开 <https://share.streamlit.io>，用 GitHub 账号登录并授权。
3. 点击 **Create app** → 选择该仓库、分支 `main`、主文件路径 `app.py`。
4. 点击 **Deploy**，等待 1–3 分钟构建完成即可拿到 `https://<app-name>.streamlit.app` 域名。

> 说明：示例数据由脚本随机生成，仅用于演示，不代表真实经营数据。