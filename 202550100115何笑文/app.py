import json
import os
from flask import Flask, render_template, request, redirect, url_for

app = Flask(__name__)

# 加载学习路线数据
DATA_PATH = os.path.join(os.path.dirname(__file__), 'data', 'roadmaps.json')

def load_roadmaps():
    with open(DATA_PATH, 'r', encoding='utf-8') as f:
        return json.load(f)

def get_all_tracks():
    data = load_roadmaps()
    return data['tracks']

def get_track_by_id(track_id):
    tracks = get_all_tracks()
    for track in tracks:
        if track['id'] == track_id:
            return track
    return None


def match_tracks(interests, grade, experience, style):
    """
    匹配算法：根据用户输入计算每个方向的匹配分数
    - interests: 用户选择的兴趣标签列表
    - grade: 年级 (freshman/sophomore/junior/senior/master1/master2)
    - experience: 编程基础 (none/one_lang/project/intern)
    - style: 学习风格 (theory/project/leetcode)
    """
    tracks = get_all_tracks()
    results = []

    # 年级映射到经验系数
    grade_coeff = {
        'freshman': 0.8,      # 大一时间充裕，适合打基础
        'sophomore': 0.9,
        'junior': 1.0,
        'senior': 1.0,        # 大四需要更明确的方向
        'master1': 1.1,       # 研究生有更强学习能力
        'master2': 1.2
    }

    for track in tracks:
        score = 0
        matched_tags = []

        # 1. 兴趣标签匹配 (60% 权重)
        for interest in interests:
            for tag in track['tags']:
                if interest.lower() in tag.lower() or tag.lower() in interest.lower():
                    score += 60 / len(interests)
                    if tag not in matched_tags:
                        matched_tags.append(tag)
                    break

        # 2. 年级适配 (15% 权重)
        if grade in ['freshman', 'sophomore']:
            # 低年级适合基础要求不高的方向
            easy_tracks = ['web-development', 'data-science', 'cloud-computing']
            if track['id'] in easy_tracks:
                score += 15
            else:
                score += 8
        else:
            # 高年级可以挑战任何方向
            score += 15

        # 3. 编程基础适配 (15% 权重)
        if experience == 'none':
            # 零基础推荐门槛低的方向
            beginner_friendly = ['web-development', 'data-science', 'cloud-computing']
            if track['id'] in beginner_friendly:
                score += 15
            else:
                score += 5
        elif experience in ['project', 'intern']:
            # 有经验者可以挑战高难度方向
            advanced_tracks = ['artificial-intelligence', 'cybersecurity', 'embedded-systems']
            if track['id'] in advanced_tracks:
                score += 15
            else:
                score += 10
        else:
            score += 10

        # 4. 学习风格匹配 (10% 权重)
        style_match = {
            'theory': ['artificial-intelligence', 'software-engineering', 'cybersecurity'],
            'project': ['web-development', 'game-development', 'embedded-systems', 'cloud-computing'],
            'leetcode': ['software-engineering', 'artificial-intelligence', 'data-science']
        }
        if track['id'] in style_match.get(style, []):
            score += 10
        else:
            score += 5

        # 应用年级系数
        score = score * grade_coeff.get(grade, 1.0)

        # 计算匹配百分比
        match_percent = min(int(score), 98)

        results.append({
            'track': track,
            'score': round(score, 1),
            'match_percent': match_percent,
            'matched_tags': matched_tags[:5],
            'reason': generate_reason(track, matched_tags, interests, experience, style)
        })

    # 按分数降序排序
    results.sort(key=lambda x: x['score'], reverse=True)
    return results


def generate_reason(track, matched_tags, interests, experience, style):
    """生成推荐理由"""
    reasons = []

    # 基于标签匹配的理由
    if matched_tags:
        reasons.append(f"你的兴趣「{'、'.join(interests)}」与{track['name']}的核心领域「{'、'.join(matched_tags[:3])}」高度契合")

    # 基于基础水平的理由
    exp_map = {
        'none': ('零基础', '从零开始逐步深入'),
        'one_lang': ('有一定编程基础', '可以较快上手核心内容'),
        'project': ('有项目经验', '可以直接挑战进阶内容'),
        'intern': ('有实习经验', '可以直接冲刺高级方向')
    }
    exp_text, exp_advice = exp_map.get(experience, ('', ''))
    reasons.append(f"你{exp_text}，{exp_advice}")

    # 基于学习风格的理由
    style_map = {
        'theory': '喜欢从理论入手，这个方向的理论体系完善',
        'project': '以项目驱动学习，这个方向实践项目丰富',
        'leetcode': '喜欢通过刷题巩固知识，这个方向有大量的算法实践机会'
    }
    if style in style_map:
        reasons.append(style_map[style])

    return reasons


@app.route('/')
def index():
    """首页 - 兴趣问卷"""
    return render_template('index.html')


@app.route('/result', methods=['POST'])
def result():
    """结果页 - 展示推荐路线"""
    # 获取用户输入
    name = request.form.get('name', '').strip()
    grade = request.form.get('grade', 'junior')
    interests = request.form.getlist('interests')
    experience = request.form.get('experience', 'none')
    style = request.form.get('style', 'project')

    # 如果没有选择兴趣，默认推荐全部
    if not interests:
        interests = ['编程']

    # 执行匹配
    results = match_tracks(interests, grade, experience, style)

    # 取前 3 个推荐
    top_results = results[:3]

    return render_template(
        'result.html',
        name=name,
        grade=grade,
        interests=interests,
        experience=experience,
        style=style,
        results=top_results,
        grade_labels={'freshman': '大一', 'sophomore': '大二', 'junior': '大三',
                       'senior': '大四', 'master1': '研一', 'master2': '研二'},
        exp_labels={'none': '零基础', 'one_lang': '学过一门语言',
                     'project': '做过小项目', 'intern': '有实习经验'},
        style_labels={'theory': '理论优先', 'project': '项目驱动', 'leetcode': '刷题导向'}
    )


def personalize_roadmap(track, experience, style):
    """
    根据用户背景个性化学习路线
    - experience: none / one_lang / project / intern
    - style: theory / project / leetcode
    """
    stages = track['stages']
    num_stages = len(stages)

    # 根据经验水平确定推荐起始阶段和跳过策略
    exp_config = {
        'none': {
            'starting_stage': 0,
            'label': '从零开始',
            'description': '你处于零基础阶段，建议从入门开始稳扎稳打，不要急于求成。',
            'stage_modifiers': [
                {'badge': '✅ 已掌握', 'badge_class': 'badge-skip'},
                {'badge': '🎯 从这里开始', 'badge_class': 'badge-start'},
                {'badge': '📌 后续学习', 'badge_class': 'badge-next'}
            ]
        },
        'one_lang': {
            'starting_stage': 0,
            'label': '快速入门',
            'description': '你已有编程基础，入门阶段可以加速通过，重点放在进阶内容上。',
            'stage_modifiers': [
                {'badge': '✅ 已掌握', 'badge_class': 'badge-skip'},
                {'badge': '⚡ 快速过一遍', 'badge_class': 'badge-review'},
                {'badge': '📌 后续学习', 'badge_class': 'badge-next'}
            ]
        },
        'project': {
            'starting_stage': max(0, num_stages - 2),
            'label': '直接进阶',
            'description': '你有项目经验，入门内容可以跳过或快速复习，建议直接从进阶阶段开始。',
            'stage_modifiers': [
                {'badge': '✅ 已掌握（可跳过）', 'badge_class': 'badge-skip'},
                {'badge': '🎯 从这里开始', 'badge_class': 'badge-start'},
                {'badge': '🚀 冲刺目标', 'badge_class': 'badge-future'}
            ]
        },
        'intern': {
            'starting_stage': num_stages - 1,
            'label': '冲刺精通',
            'description': '你有实习经验，基础已经扎实，建议直接冲刺精通阶段，提升到专家水平。',
            'stage_modifiers': [
                {'badge': '✅ 已掌握（可跳过）', 'badge_class': 'badge-skip'},
                {'badge': '🚀 从这里冲刺', 'badge_class': 'badge-start'},
                {'badge': '🏆 专家之路', 'badge_class': 'badge-future'}
            ]
        }
    }

    config = exp_config.get(experience, exp_config['none'])

    # 为每个阶段添加个性化标记
    personalized_stages = []
    for i, stage in enumerate(stages):
        stage_copy = dict(stage)
        courses = []

        for course in stage['courses']:
            course_copy = dict(course)

            # 根据学习风格调整课程建议
            if style == 'theory':
                course_copy['style_tip'] = f"💡 理论学习重点：深入理解「{course['name']}」的原理和数学基础"
            elif style == 'project':
                if 'project_idea' in course_copy:
                    course_copy['style_tip'] = f"🛠️ 实践重点：完成项目——{course_copy['project_idea']}"
                else:
                    course_copy['style_tip'] = f"🛠️ 建议边学边做一个小项目来巩固"
            elif style == 'leetcode':
                course_copy['style_tip'] = f"💪 建议找 {course['name']} 相关的算法题练习，巩固知识点"

            # 根据经验水平调整学习建议
            if experience == 'none':
                course_copy['exp_tip'] = '📖 仔细学习，打好基础'
            elif experience == 'one_lang':
                course_copy['exp_tip'] = '⚡ 已掌握编程，可以加快节奏'
            elif experience == 'project':
                if i == 0:
                    course_copy['exp_tip'] = '✅ 快速复习即可'
                elif i == 1:
                    course_copy['exp_tip'] = '🎯 重点投入，巩固提升'
                else:
                    course_copy['exp_tip'] = '🚀 冲刺高级内容'
            elif experience == 'intern':
                if i < num_stages - 1:
                    course_copy['exp_tip'] = '✅ 已掌握，可跳过'
                else:
                    course_copy['exp_tip'] = '🏆 成为该领域专家'

            courses.append(course_copy)

        stage_copy['courses'] = courses

        # 分配阶段标记
        modifiers = config['stage_modifiers']
        if num_stages == 1:
            stage_copy['badge'] = modifiers[0]['badge'] if modifiers else None
            stage_copy['badge_class'] = modifiers[0]['badge_class'] if modifiers else ''
        elif num_stages == 2:
            idx = 0 if i == 0 else 2
            stage_copy['badge'] = modifiers[idx]['badge'] if idx < len(modifiers) else None
            stage_copy['badge_class'] = modifiers[idx]['badge_class'] if idx < len(modifiers) else ''
        else:
            if i < config['starting_stage']:
                stage_copy['badge'] = modifiers[0]['badge']
                stage_copy['badge_class'] = modifiers[0]['badge_class']
            elif i == config['starting_stage']:
                stage_copy['badge'] = modifiers[1]['badge']
                stage_copy['badge_class'] = modifiers[1]['badge_class']
            else:
                stage_copy['badge'] = modifiers[2]['badge'] if len(modifiers) > 2 else modifiers[1]['badge']
                stage_copy['badge_class'] = modifiers[2]['badge_class'] if len(modifiers) > 2 else modifiers[1]['badge_class']

        stage_copy['is_focus'] = (i >= config['starting_stage'])
        personalized_stages.append(stage_copy)

    # 根据经验计算预估学习时间
    total_hours = sum(c['estimated_hours'] for s in personalized_stages for c in s['courses'])
    if experience == 'none':
        adjusted_hours = total_hours
        adjusted_months_range = f"{sum(int(s['estimated_months'].split('-')[0].strip()) for s in stages)}-{sum(int(s['estimated_months'].split('-')[1].strip().replace(' 个月','').replace('个月','')) for s in stages)}"
    elif experience == 'one_lang':
        adjusted_hours = int(total_hours * 0.8)
        min_m = sum(int(s['estimated_months'].split('-')[0].strip()) for s in stages) - 2
        max_m = sum(int(s['estimated_months'].split('-')[1].strip().replace(' 个月','').replace('个月','')) for s in stages) - 2
        adjusted_months_range = f"{max(1, min_m)}-{max(2, max_m)}"
    elif experience == 'project':
        adjusted_hours = int(total_hours * 0.55)
        min_m = max(1, int(sum(int(s['estimated_months'].split('-')[0].strip()) for s in stages) * 0.55))
        max_m = max(2, int(sum(int(s['estimated_months'].split('-')[1].strip().replace(' 个月','').replace('个月','')) for s in stages) * 0.55))
        adjusted_months_range = f"{min_m}-{max_m}"
    elif experience == 'intern':
        adjusted_hours = int(total_hours * 0.3)
        last_stage = stages[-1] if stages else None
        if last_stage:
            parts = last_stage['estimated_months'].split('-')
            adjusted_months_range = f"{int(parts[0].strip())}-{int(parts[1].strip().replace(' 个月','').replace('个月',''))}"
        else:
            adjusted_months_range = "1-3"
    else:
        adjusted_hours = total_hours
        adjusted_months_range = "6-12"

    return {
        'stages': personalized_stages,
        'total_hours': adjusted_hours,
        'total_months_range': adjusted_months_range,
        'starting_label': config['label'],
        'personalized_description': config['description'],
        'starting_stage_index': config['starting_stage'],
        'experience': experience,
        'style': style
    }


@app.route('/roadmap/<track_id>')
def roadmap_detail(track_id):
    """详情页 - 某个方向的完整学习路线（支持个性化参数）"""
    track = get_track_by_id(track_id)
    if not track:
        return redirect(url_for('index'))

    # 从查询参数获取用户背景（从结果页跳转时携带）
    experience = request.args.get('experience', 'none')
    style = request.args.get('style', 'project')

    # 个性化路线
    personalized = personalize_roadmap(track, experience, style)

    return render_template(
        'roadmap_detail.html',
        track=track,
        total_hours=personalized['total_hours'],
        total_months_range=personalized['total_months_range'],
        personalized_stages=personalized['stages'],
        starting_label=personalized['starting_label'],
        personalized_description=personalized['personalized_description'],
        experience=experience,
        style=style,
        exp_labels={'none': '零基础', 'one_lang': '学过一门语言',
                     'project': '做过小项目', 'intern': '有实习经验'},
        style_labels={'theory': '理论优先', 'project': '项目驱动', 'leetcode': '刷题导向'}
    )


@app.route('/all-tracks')
def all_tracks():
    """浏览所有方向"""
    tracks = get_all_tracks()
    return render_template('all_tracks.html', tracks=tracks)


if __name__ == '__main__':
    # 本地开发用 debug 模式，部署到 Render 时 gunicorn 直接导入 app 对象
    import os as _os
    debug_mode = _os.environ.get('FLASK_DEBUG', '1') == '1'
    app.run(debug=debug_mode, host='0.0.0.0', port=int(_os.environ.get('PORT', 5000)))
