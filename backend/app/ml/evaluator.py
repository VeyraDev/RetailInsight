def clustering_insights(result: dict) -> list[str]:
    tips: list[str] = []
    if result.get("warning"):
        tips.append(result["warning"])
    means = result.get("cluster_means", [])
    for cm in means:
        m = cm.get("means", {})
        sales = m.get("Sales", 0)
        profit = m.get("Profit", 0)
        discount = m.get("Discount", 0)
        if profit < 0:
            tips.append(f"簇 {cm['cluster']}：平均利润为负（约 {profit}），需关注折扣与成本。")
        elif sales > 0 and profit / max(sales, 1) < 0.05:
            tips.append(f"簇 {cm['cluster']}：高销售额但利润率偏低，类似「高销低利」订单。")
        if discount > 0.15:
            tips.append(f"簇 {cm['cluster']}：平均折扣较高（{discount:.2f}），可能影响利润。")
    sil = result.get("metrics", {}).get("silhouette")
    if sil is not None and sil >= 0.2:
        tips.append(f"轮廓系数 {sil}，聚类结构较清晰。")
    if not tips:
        tips.append("已完成分群，可在各簇均值基础上解读业务价值。")
    return tips[:5]


def classification_insights(result: dict) -> list[str]:
    m = result.get("metrics", {})
    f1 = m.get("f1", 0)
    tips = [f"F1={f1}，模型对亏损订单识别能力{'较好' if f1 >= 0.6 else '一般'}。"]
    imp = result.get("feature_importance", [])[:3]
    for item in imp:
        tips.append(f"特征「{item['feature']}」对亏损预测影响较大。")
    tips.append("业务上可用于提前识别高折扣、低利润风险订单。")
    return tips[:5]


def regression_insights(result: dict) -> list[str]:
    m = result.get("metrics", {})
    r2 = m.get("r2", 0)
    tips = [f"R²={r2}，模型对销售额解释度{'较好' if r2 >= 0.5 else '一般'}。"]
    tips.append(f"RMSE={m.get('rmse', 0)}，可用于销售预测误差评估。")
    imp = result.get("feature_importance", [])[:3]
    for item in imp:
        tips.append(f"「{item['feature']}」对销售额预测贡献较大。")
    return tips[:5]
