"""
3DForge 知识图谱引擎
将 JSON 对象数据构建为可查询的知识图谱
支持：概念检索、关系推理、组合生成
"""

import json
import os
from pathlib import Path
from typing import Optional

KNOWLEDGE_DIR = Path(__file__).parent


class KnowledgeGraph:
    """3D 内容知识图谱"""

    def __init__(self):
        self.nodes = {}       # id -> node_data
        self.edges = []       # (source_id, relation, target_id)
        self.categories = {}  # category -> [node_ids]
        self.index = {}       # keyword -> [node_ids]

        self._load_all()
        self._build_relations()
        self._build_index()

    def _load_all(self):
        """加载所有 JSON 文件"""
        for json_file in sorted(KNOWLEDGE_DIR.glob("objects_*.json")):
            try:
                with open(json_file, "r", encoding="utf-8") as f:
                    data = json.load(f)
                for obj in data.get("objects", []):
                    node_id = obj.get("id")
                    if node_id:
                        self.nodes[node_id] = obj
                        cat = obj.get("category", "unknown")
                        if cat not in self.categories:
                            self.categories[cat] = []
                        self.categories[cat].append(node_id)
            except Exception as e:
                print(f"[KnowledgeGraph] 加载失败 {json_file}: {e}")

    def _build_relations(self):
        """构建节点间的关系"""
        # 1. 类别继承关系
        category_parents = {
            "character": "concept",
            "animal": "concept",
            "vehicle": "concept",
            "building": "concept",
            "furniture": "concept",
            "food": "concept",
            "plant": "concept",
            "electronics": "concept",
            "tool": "concept",
            "instrument": "concept",
            "toy": "concept",
            "clothing": "concept",
            "household": "concept",
            "sport": "concept",
            "nature": "concept",
            "space": "concept",
            "fantasy": "concept",
            "scene": "concept",
            "data_viz": "concept",
            "medical": "concept",
            "science": "concept",
            "history": "concept",
            "mythology": "concept",
            "yoga": "concept",
            "martial_arts": "concept",
            "dance": "concept",
            "color": "property",
            "shape": "property",
            "texture": "property",
            "animation": "property",
        }

        for cat, parent in category_parents.items():
            for node_id in self.categories.get(cat, []):
                self.edges.append((node_id, "is_a", f"category:{cat}"))
                self.edges.append((f"category:{cat}", "is_a", f"category:{parent}"))

        # 2. 颜色关联
        for node_id, node in self.nodes.items():
            colors = node.get("colors", [])
            for color in colors:
                self.edges.append((node_id, "has_color", f"color:{color}"))

        # 3. 部件关联
        for node_id, node in self.nodes.items():
            parts = node.get("parts", [])
            for part in parts:
                self.edges.append((node_id, "has_part", f"part:{part}"))

        # 4. 特征关联
        for node_id, node in self.nodes.items():
            features = node.get("features", [])
            for feature in features:
                self.edges.append((node_id, "has_feature", f"feature:{feature}"))

        # 5. 相似关系（同类别）
        for cat, node_ids in self.categories.items():
            for i, nid1 in enumerate(node_ids):
                for nid2 in node_ids[i+1:]:
                    # 计算相似度
                    sim = self._calc_similarity(self.nodes[nid1], self.nodes[nid2])
                    if sim > 0.3:
                        self.edges.append((nid1, "similar_to", nid2))

    def _calc_similarity(self, node1: dict, node2: dict) -> float:
        """计算两个节点的相似度"""
        score = 0.0

        # 颜色重叠
        colors1 = set(node1.get("colors", []))
        colors2 = set(node2.get("colors", []))
        if colors1 and colors2:
            color_overlap = len(colors1 & colors2) / len(colors1 | colors2)
            score += color_overlap * 0.3

        # 部件重叠
        parts1 = set(node1.get("parts", []))
        parts2 = set(node2.get("parts", []))
        if parts1 and parts2:
            part_overlap = len(parts1 & parts2) / len(parts1 | parts2)
            score += part_overlap * 0.4

        # 特征重叠
        feat1 = set(node1.get("features", []))
        feat2 = set(node2.get("features", []))
        if feat1 and feat2:
            feat_overlap = len(feat1 & feat2) / len(feat1 | feat2)
            score += feat_overlap * 0.3

        return score

    def _build_index(self):
        """构建关键词索引"""
        for node_id, node in self.nodes.items():
            # 名称分词索引
            name = node.get("name", "")
            for char in name:
                if len(char.strip()) > 0:
                    if char not in self.index:
                        self.index[char] = []
                    self.index[char].append(node_id)

            # 特征索引
            for feat in node.get("features", []):
                for char in feat:
                    if len(char.strip()) > 0:
                        if char not in self.index:
                            self.index[char] = []
                        self.index[char].append(node_id)

            # 类别索引
            cat = node.get("category", "")
            if cat not in self.index:
                self.index[cat] = []
            self.index[cat].append(node_id)

    # ========== 查询接口 ==========

    def get_node(self, node_id: str) -> Optional[dict]:
        """获取节点"""
        return self.nodes.get(node_id)

    def search(self, query: str, top_k: int = 10) -> list:
        """搜索节点（关键词匹配 + 模糊匹配）"""
        scores = {}

        for node_id, node in self.nodes.items():
            score = 0.0
            name = node.get("name", "")
            features = node.get("features", [])
            parts = node.get("parts", [])
            cat = node.get("category", "")

            # 精确匹配名称（最高权重）
            if query in name:
                score += 10.0
            elif name in query:
                score += 8.0

            # 名称字符匹配
            name_chars = set(name)
            query_chars = set(query)
            overlap = len(name_chars & query_chars)
            if overlap > 0:
                score += overlap * 1.5

            # 特征匹配
            for feat in features:
                if query in feat or feat in query:
                    score += 3.0
                for char in query:
                    if char in feat:
                        score += 0.3

            # 部件匹配
            for part in parts:
                if query in part or part in query:
                    score += 2.0

            # 类别匹配
            if query in cat or cat in query:
                score += 1.0

            if score > 0:
                scores[node_id] = score

        # 排序返回
        sorted_results = sorted(scores.items(), key=lambda x: -x[1])
        return [self.nodes[nid] for nid, _ in sorted_results[:top_k]]

    def get_by_category(self, category: str) -> list:
        """按类别获取"""
        node_ids = self.categories.get(category, [])
        return [self.nodes[nid] for nid in node_ids if nid in self.nodes]

    def get_relations(self, node_id: str, relation: str = None) -> list:
        """获取节点的关系"""
        results = []
        for src, rel, tgt in self.edges:
            if src == node_id and (relation is None or rel == relation):
                results.append({"source": src, "relation": rel, "target": tgt})
        return results

    def get_similar(self, node_id: str, top_k: int = 5) -> list:
        """获取相似节点"""
        similar = []
        for src, rel, tgt in self.edges:
            if rel == "similar_to":
                if src == node_id:
                    similar.append(tgt)
                elif tgt == node_id:
                    similar.append(src)

        return [self.nodes[nid] for nid in similar[:top_k] if nid in self.nodes]

    def get_parts(self, node_id: str) -> list:
        """获取节点的部件"""
        node = self.nodes.get(node_id)
        if not node:
            return []
        return node.get("parts", [])

    def get_colors(self, node_id: str) -> list:
        """获取节点的颜色"""
        node = self.nodes.get(node_id)
        if not node:
            return []
        return node.get("colors", [])

    # ========== 推理接口 ==========

    def compose(self, concepts: list) -> dict:
        """
        组合多个概念，生成 3D 方案

        例如: compose(["car", "wings", "red"])
        → 汽车的基础部件 + 翅膀部件 + 红色
        """
        base_parts = []
        extra_parts = []
        colors = []
        features = []

        # 中文关键词映射
        keyword_map = {
            "车": "vehicle", "汽车": "vehicle", "跑车": "vehicle",
            "飞机": "vehicle", "火箭": "vehicle", "船": "vehicle",
            "人": "character", "机器人": "character", "超人": "character",
            "动物": "animal", "猫": "animal", "狗": "animal", "龙": "animal",
            "建筑": "building", "房子": "building", "城堡": "building",
            "食物": "food", "蛋糕": "food", "披萨": "food",
            "乐器": "instrument", "吉他": "instrument", "钢琴": "instrument",
            "场景": "scene", "火山": "scene", "森林": "scene",
            "太空": "space", "星球": "space", "火箭": "space",
            "幻想": "fantasy", "魔法": "fantasy",
        }

        # 颜色词
        color_words = {
            "红": "#FF0000", "蓝": "#0066CC", "绿": "#00E676",
            "黄": "#FFD600", "紫": "#7B1FA2", "粉": "#FF4081",
            "橙": "#FF6B00", "黑": "#1A1A2E", "白": "#FFFFFF",
            "金": "#FFD700", "银": "#C0C0C0",
        }

        for concept in concepts:
            # 颜色检查
            is_color = False
            for color_name, color_hex in color_words.items():
                if color_name in concept:
                    colors.append(color_hex)
                    is_color = True
                    break
            if is_color:
                continue

            # 直接 ID 匹配
            node = self.nodes.get(concept)
            if node:
                base_parts.extend(node.get("parts", []))
                features.extend(node.get("features", []))
                continue

            # 类别匹配
            matched = False
            for keyword, category in keyword_map.items():
                if keyword in concept:
                    cat_nodes = self.get_by_category(category)
                    if cat_nodes:
                        # 找最匹配的节点
                        best = None
                        best_score = 0
                        for n in cat_nodes:
                            score = 0
                            name = n.get("name", "")
                            for c in concept:
                                if c in name:
                                    score += 1
                            if score > best_score:
                                best_score = score
                                best = n
                        if best:
                            base_parts.extend(best.get("parts", []))
                            features.extend(best.get("features", []))
                            matched = True
                            break

            if not matched:
                # 搜索匹配
                results = self.search(concept, top_k=1)
                if results:
                    node = results[0]
                    # 附加部件（不作为主体）
                    extra_parts.extend(node.get("parts", [])[:3])
                    features.extend(node.get("features", [])[:2])

        # 合并，主体部件在前，附加部件在后
        all_parts = base_parts + extra_parts
        all_parts = list(dict.fromkeys(all_parts))  # 去重保序
        colors = list(dict.fromkeys(colors))
        features = list(dict.fromkeys(features))

        return {
            "parts": all_parts,
            "colors": colors[:5] if colors else ["#FFFFFF"],
            "features": features[:10],
        }

    def infer_parts(self, description: str) -> dict:
        """
        从描述中推断部件

        例如: "带翅膀的红色跑车"
        → 搜索"跑车"获取基础部件 + 搜索"翅膀"获取翅膀部件 + 红色
        """
        import re

        # 清理输入：只去掉最明显的动词前缀
        clean = description
        for word in ["做一个", "生成一个", "创建一个", "帮我做一个", "想要一个"]:
            clean = clean.replace(word, "")
        clean = clean.strip()

        # 提取关键词：按空格/标点切分 + 滑动窗口
        keywords = []

        # 按空格和标点切分
        parts = re.split(r'[，。！？、\s]+', clean)
        for part in parts:
            if len(part) <= 1:
                continue
            keywords.append(part)

        # 滑动窗口：2-4字的子串
        for seg in parts:
            if len(seg) >= 2:
                for window in [4, 3, 2]:
                    for i in range(len(seg) - window + 1):
                        sub = seg[i:i+window]
                        if sub not in keywords:
                            keywords.append(sub)

        # 去重保序 + 按长度降序（优先匹配长词）
        keywords = list(dict.fromkeys(keywords))
        keywords.sort(key=len, reverse=True)

        parts = []
        colors = []
        main_object = None

        # 颜色词
        color_words = {
            "红色": "#FF0000", "蓝色": "#0066CC", "绿色": "#00E676",
            "黄色": "#FFD600", "紫色": "#7B1FA2", "粉色": "#FF4081",
            "橙色": "#FF6B00", "黑色": "#1A1A2E", "白色": "#FFFFFF",
            "金色": "#FFD700", "银色": "#C0C0C0",
            "红": "#FF0000", "蓝": "#0066CC", "绿": "#00E676",
            "黄": "#FFD600", "紫": "#7B1FA2", "粉": "#FF4081",
        }

        for kw in keywords:
            # 检查颜色
            for color_name, color_hex in color_words.items():
                if color_name in kw:
                    colors.append(color_hex)
                    break

            # 搜索知识图谱
            results = self.search(kw, top_k=3)
            for node in results:
                node_parts = node.get("parts", [])
                node_name = node.get("name", "")
                node_id = node.get("id", "")

                # 检查是否是主体对象（名称包含关键词 或 关键词包含名称）
                # 排除颜色词、属性词
                is_color_word = any(c in kw for c in ["红","蓝","绿","黄","紫","粉","橙","黑","白","金","银"])
                is_style_word = kw in ["可爱","漂亮","华丽","简约","现代","复古","卡通","写实"]

                is_main = (kw in node_name) or (node_name in kw) or (kw in node_id)
                is_main = is_main and not is_color_word and not is_style_word

                if is_main and main_object is None:
                    main_object = node_name
                    parts.extend(node_parts)
                elif not is_main:
                    # 附加部件（只取特色部件）
                    common_parts = {"head", "body", "legs", "arms", "wheels", "roof"}
                    special_parts = [p for p in node_parts if p not in common_parts]
                    parts.extend(special_parts[:3])

        # 去重
        parts = list(dict.fromkeys(parts))
        colors = list(dict.fromkeys(colors))

        return {
            "parts": parts if parts else ["main_body"],
            "colors": colors[:3] if colors else ["#FFFFFF"],
            "keywords": keywords,
            "main_object": main_object,
            "category": next(
                (
                    node.get("category")
                    for node in self.nodes.values()
                    if node.get("name") == main_object
                ),
                None,
            ),
        }

    def stats(self) -> dict:
        """统计信息"""
        return {
            "total_nodes": len(self.nodes),
            "total_edges": len(self.edges),
            "categories": {cat: len(ids) for cat, ids in self.categories.items()},
        }


# 全局实例
_kg = None

def get_knowledge_graph() -> KnowledgeGraph:
    """获取知识图谱单例"""
    global _kg
    if _kg is None:
        _kg = KnowledgeGraph()
    return _kg
