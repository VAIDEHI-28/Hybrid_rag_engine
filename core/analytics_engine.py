import pandas as pd

class AnalyticsEngine:
    def __init__(self, df, schema):
        self.df = df
        self.schema = schema

    def _real_col(self, semantic):
        if semantic not in self.schema:
            raise ValueError(f"Unknown column: {semantic}")
        return self.schema[semantic]

    def run(self, plan):
        df = self.df.copy()

        # 1️⃣ Apply filters
        for k, v in (plan.get("filters") or {}).items():
            real = self._real_col(k)
            df = df[df[real].astype(str).str.lower() == str(v).lower()]

        if df.empty:
            return None

        op = plan["operation"]
        metric = self._real_col(plan["metric"])

        # 2️⃣ Grouping
        if plan.get("groupby"):
            group = self._real_col(plan["groupby"])
            grouped = df.groupby(group)[metric]

            result = self._apply_op(grouped, op)

        else:
            result = self._apply_op(df[metric], op)

        # 3️⃣ Sorting
        if plan.get("sort"):
            reverse = plan["sort"] == "desc"
            result = dict(sorted(result.items(), key=lambda x: x[1], reverse=reverse))

        # 4️⃣ Limit
        if plan.get("limit"):
            k = plan["limit"]
            result = dict(list(result.items())[:k])

        return result

    def _apply_op(self, series, op):
        if op == "sum":
            return series.sum()
        if op == "avg":
            return round(series.mean(), 2)
        if op == "max":
            return series.max()
        if op == "min":
            return series.min()
        if op == "count":
            return int(series.count())
        if op == "count_unique":
            return int(series.nunique())
        if op == "list_unique":
            return series.dropna().unique().tolist()

        raise ValueError(f"Unsupported operation: {op}")
