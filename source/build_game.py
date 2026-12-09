#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
星月森林狼人杀 - 一键打包脚本 (方式 B：微软神经网络拟人语音)
使用前请先安装：pip3 install edge-tts
将 桌游.jpeg、starlight_werewolf.html 和本脚本放在同一目录后运行：python3 build_game.py
"""

import asyncio
import base64
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

try:
    import edge_tts
except ImportError:
    print("未检测到 edge-tts，请先在终端运行：pip3 install edge-tts")
    sys.exit(1)

BG_IMAGE = "桌游.jpeg"
TEMPLATE_HTML = "starlight_werewolf.html"
OUTPUT_HTML = "星月森林狼人杀_成品.html"

# 线上版（site/）：iOS「添加到主屏幕」只认真实图片文件，data: URI 会被静默忽略，
# 所以线上那份必须把内联图标换成 icons/*.png 的真实链接。
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
SITE_DIR = os.path.normpath(os.path.join(PROJECT_ROOT, "..", "site"))
ICON_SRC_DIR = os.path.normpath(os.path.join(PROJECT_ROOT, "..", "appicon"))
SITE_ICONS = ["apple-touch-icon.png", "icon-192.png", "icon-512.png"]
SITE_SOURCE = ["build_game.py", "starlight_werewolf.html", "使用说明.txt", "桌游.jpeg"]

# 为上帝和 5 位 AI 角色匹配不同风格的微软神经网络中文拟人音色
VOICE_MAP = {
    "god": ("zh-CN-YunxiNeural", "-5%", "+0Hz"),      # 沉稳温柔故事旁白
    "p2":  ("zh-CN-XiaoxiaoNeural", "+8%", "+6Hz"), # 仓鼠骑士：元气童声
    "p3":  ("zh-CN-YunjianNeural", "-4%", "-4Hz"),    # 斗笠鼠侠：侠客沉稳音
    "p4":  ("zh-CN-YunyangNeural", "-8%", "-6Hz"),    # 卫衣河马：憨厚暖男音
    "p5":  ("zh-CN-XiaoyiNeural", "-6%", "+2Hz"),     # 耳机毛球：慵懒少年/少女音
    "p6":  ("zh-CN-liaoning-XiaobeiNeural", "-4%", "-2Hz"), # 武士柴犬：特色反差萌
    "child": ("zh-CN-XiaoxiaoNeural", "+2%", "+12Hz"), # 1号星月兔本音：比仓鼠更软一点
}

VOICE_LINES = {
    "god_night": "天黑请闭眼，星月森林进入梦乡啦。",
    "god_wolf": "调皮小狼请睁眼，商量一下今晚想和谁恶作剧。",
    "god_seer": "预言家请睁眼，选一位小伙伴看看他的真实身份吧。",
    "god_witch": "女巫请睁眼，今晚有人被小狼恶作剧了，要使用神奇药水吗？",
    "god_day_safe": "天亮了！昨晚是个平安夜，大家全都安然无恙。",
    "god_day_out": "天亮了！昨晚有小伙伴中了小狼的瞌睡魔法，暂时去休息啦。",
    "god_discuss": "现在进入白天讨论时间，大家轮流说说自己的发现吧。",
    "god_child_turn": "轮到1号星月兔发言啦！按住麦克风说话，或者点下方卡片发言吧。",
    "god_child_turn_rec": "轮到1号星月兔发言啦！可以点一下按钮，录下自己的声音，也可以点下面的卡片发言。",
    "god_child_turn_card": "轮到1号星月兔发言啦！点下面的卡片，选一句话说说吧。",
    "god_vote": "讨论结束，请点击你最怀疑的小伙伴头像，投出关键一票！",
    "god_win_good": "太棒啦！所有调皮小狼都被找出来了，森林好人阵营获得胜利！",
    "god_win_wolf": "调皮小狼赢得啦！没关系，我们再来一局，下次一定能抓到它们！",

    "p2_good_1": "我是勇敢的仓鼠骑士，昨晚我一直在擦盾牌，绝对是好人！",
    "p2_good_2": "我觉得大家都很可爱，不过刚才我好像听到右边有奇怪的脚步声。",
    "p2_wolf_1": "哎呀别看我呀，我昨晚睡得可香了，绝对没有偷吃大家的点心！",
    "p2_wolf_2": "我猜肯定是4号或者5号干的，咱们快点投票结束吧！",
    "p2_reply_sus": "哇！星月兔你为什么怀疑我呀？我的小盾牌可是保护好人的！",

    "p3_good_1": "在下斗笠鼠侠，昨晚风平浪静，我一直在屋顶看星星，我是好人。",
    "p3_good_2": "听完大家的发言，我觉得说话最着急的那位最可疑。",
    "p3_wolf_1": "咳咳，昨晚我……我其实一直戴着斗笠在打坐，真的什么都没做。",
    "p3_wolf_2": "我觉得星月兔说得有道理，但我更怀疑旁边的河马兄。",
    "p3_reply_sus": "冤枉啊！星月兔，在下向来光明磊落，绝不是调皮小狼！",

    "p4_good_1": "大家好呀，我是卫衣河马，昨晚我喝了杯热牛奶就睡着了，我是好人。",
    "p4_good_2": "我有点迷糊，大家觉得谁像小狼，我就跟着好人一起投。",
    "p4_wolf_1": "那个……其实我昨晚起夜喝水，真的没有去敲别人的门，别投我呀。",
    "p4_wolf_2": "我觉得大家都挺像好人的，要不我们随便投一个吧？",
    "p4_reply_sus": "啊？星月兔你在说我吗？我这么老实，怎么会是小狼呢。",

    "p5_good_1": "哈欠……我戴着耳机听音乐呢，昨晚啥也没干，我是纯纯的好人。",
    "p5_good_2": "刚才有人说话支支吾吾的，耳朵尖的我一下子就听出来啦。",
    "p5_wolf_1": "干嘛都看我，我耳机里音乐开那么大声，怎么可能出去捣乱嘛。",
    "p5_wolf_2": "随便投吧，我觉得2号仓鼠骑士刚才眼神躲躲闪闪的。",
    "p5_reply_sus": "喂喂，星月兔你别乱猜呀，我只是困了，可不是小狼！",

    "p6_good_1": "我是武士柴犬，昨晚我守在门边，没发现异常，我是善良的好人。",
    "p6_good_2": "大家冷静想想，真正的好人不会害怕被大家讨论的。",
    "p6_wolf_1": "哼，我昨晚早就睡了，谁说我是小狼，我就……我就有点紧张了。",
    "p6_wolf_2": "我怀疑3号或者5号，他们刚才的样子很可疑。",
    "p6_reply_sus": "星月兔，你怀疑我吗？好吧，但我真的只是个普通的柴犬武士。",

    # 1号星月兔自己的预合成台词（避免用浏览器 TTS 造成音色跳戏）
    "child_good": "我是星月兔，我是善良的好人，大家一定要相信我呀！",
    "child_sus_2": "我觉得2号仓鼠骑士刚才有点可疑，我们投票看看好不好？",
    "child_sus_3": "我觉得3号斗笠鼠侠刚才有点可疑，我们投票看看好不好？",
    "child_sus_4": "我觉得4号卫衣河马刚才有点可疑，我们投票看看好不好？",
    "child_sus_5": "我觉得5号耳机毛球刚才有点可疑，我们投票看看好不好？",
    "child_sus_6": "我觉得6号武士柴犬刚才有点可疑，我们投票看看好不好？",
    "child_wait": "我先听听大家怎么说，再决定投谁。",

    # ===== 语音拼装片段（动态句子由这些短片段串起来，覆盖所有决策点） =====
    "n_1": "1号", "n_2": "2号", "n_3": "3号",
    "n_4": "4号", "n_5": "5号", "n_6": "6号",
    "nm_1": "星月兔", "nm_2": "仓鼠骑士", "nm_3": "斗笠鼠侠",
    "nm_4": "卫衣河马", "nm_5": "耳机毛球", "nm_6": "武士柴犬",
    "r_wolf": "调皮小狼",
    "r_good": "善良的好人",
    "r_wolf_end": "调皮小狼！",
    "r_good_end": "善良的好人！",

    # ===== 整句录制：查验结果 6 号 × 2 身份，投票结果 6 号 × 2 身份 =====
    # 这些句子原本是 4~5 段片段拼接，句间停顿很硬；整句录后语气自然，
    # 且以后想换名字/换角色，只需改这里 + 重打包（缓存会自动重合成）。
    "chk_1_g": "你查验的是 1号 星月兔，他是善良的好人！",
    "chk_1_w": "你查验的是 1号 星月兔，他是调皮小狼！",
    "chk_2_g": "你查验的是 2号 仓鼠骑士，他是善良的好人！",
    "chk_2_w": "你查验的是 2号 仓鼠骑士，他是调皮小狼！",
    "chk_3_g": "你查验的是 3号 斗笠鼠侠，他是善良的好人！",
    "chk_3_w": "你查验的是 3号 斗笠鼠侠，他是调皮小狼！",
    "chk_4_g": "你查验的是 4号 卫衣河马，他是善良的好人！",
    "chk_4_w": "你查验的是 4号 卫衣河马，他是调皮小狼！",
    "chk_5_g": "你查验的是 5号 耳机毛球，他是善良的好人！",
    "chk_5_w": "你查验的是 5号 耳机毛球，他是调皮小狼！",
    "chk_6_g": "你查验的是 6号 武士柴犬，他是善良的好人！",
    "chk_6_w": "你查验的是 6号 武士柴犬，他是调皮小狼！",

    "vote_1_g": "大家投票决定了，1号 星月兔 暂时离场休息。他的真实身份是善良的好人！",
    "vote_1_w": "大家投票决定了，1号 星月兔 暂时离场休息。他的真实身份是调皮小狼！",
    "vote_2_g": "大家投票决定了，2号 仓鼠骑士 暂时离场休息。他的真实身份是善良的好人！",
    "vote_2_w": "大家投票决定了，2号 仓鼠骑士 暂时离场休息。他的真实身份是调皮小狼！",
    "vote_3_g": "大家投票决定了，3号 斗笠鼠侠 暂时离场休息。他的真实身份是善良的好人！",
    "vote_3_w": "大家投票决定了，3号 斗笠鼠侠 暂时离场休息。他的真实身份是调皮小狼！",
    "vote_4_g": "大家投票决定了，4号 卫衣河马 暂时离场休息。他的真实身份是善良的好人！",
    "vote_4_w": "大家投票决定了，4号 卫衣河马 暂时离场休息。他的真实身份是调皮小狼！",
    "vote_5_g": "大家投票决定了，5号 耳机毛球 暂时离场休息。他的真实身份是善良的好人！",
    "vote_5_w": "大家投票决定了，5号 耳机毛球 暂时离场休息。他的真实身份是调皮小狼！",
    "vote_6_g": "大家投票决定了，6号 武士柴犬 暂时离场休息。他的真实身份是善良的好人！",
    "vote_6_w": "大家投票决定了，6号 武士柴犬 暂时离场休息。他的真实身份是调皮小狼！",

    # 开场身份（发完牌先告诉孩子自己是谁、能做什么）
    "god_intro_seer": "你是预言家！今晚你可以选一位小伙伴，看看他到底是好人还是小狼。",
    "god_intro_witch": "你是女巫！你有一瓶解药，还有一瓶瞌睡药水，要省着用哦。",
    "god_intro_wolf": "你是调皮小狼！今晚你和另一只小狼一起，选一位小伙伴去恶作剧。",

    # 操作提示与结果播报
    "f_act_wolf": "点一下你想恶作剧的小伙伴吧。",
    "f_chk_is": "你查验的是",
    "f_chk_good": "，他是善良的好人！",
    "f_chk_wolf": "，他是调皮小狼！",
    "f_witch_is": "被恶作剧的小朋友是",
    "f_witch_options": "你可以用解药救他，也可以用瞌睡药水让另一个人睡着，或者今晚什么都不做。",
    "f_witch_opt_no_save": "你的解药已经用过了。你可以用瞌睡药水让另一个人睡着，或者今晚什么都不做。",
    "f_witch_opt_no_poison": "你的瞌睡药水已经用过了。你可以用解药救他，或者今晚什么都不做。",
    "f_witch_opt_none": "今晚没有药水可以用了，先闭上眼睛休息吧。",
    "f_witch_poison_pick": "点一下你想让他睡着的小伙伴。",
    "f_witch_poison_ok": "好的，今晚他会睡着。",
    "f_witch_saved": "好的，你用解药救了他。",
    "f_witch_none": "好的，今晚先不用药水。",
    "f_day_pre": "天亮了！昨晚",
    "f_day_post": "中了瞌睡魔法，先去休息啦。",
    "f_join": "和",
    "f_vote_pre": "大家投票决定了，",
    "f_vote_mid": "暂时离场休息。他的真实身份是",
    "f_end_wolves_pre": "这一局，调皮小狼是",
    "f_end_tail": "。点下面的按钮，再来一局吧。",
    "f_child_options": "你可以说：我是好人。也可以说出你怀疑几号。或者说，先听听大家怎么说。",
    "f_no_target": "现在没有可以选的小伙伴，跳过这一步吧。",
}


# ---- 体积优化：音频重编码 + 背景图缩放（有 ffmpeg 就自动生效，没有则跳过） ----
AUDIO_BITRATE = "24k"   # edge-tts 原始是 48kbps；24k 单声道约省一半体积，语音仍清晰
BG_MAX_WIDTH = 2048     # 背景原图 2720 宽；缩到 2048 在 iPad 上看不出差别，体积省一半
HAS_FFMPEG = shutil.which("ffmpeg") is not None
ENCODE_DIR = os.path.join(".audio_cache", "_enc")


def _ffmpeg(args, data=b""):
    try:
        p = subprocess.run(args, input=data, capture_output=True)
    except Exception:
        return None
    return p.stdout if p.returncode == 0 and p.stdout else None


def optimize_mp3(data: bytes) -> bytes:
    """把合成出来的 MP3 重编码成低码率单声道，体积约减半。结果按内容哈希缓存。"""
    if not HAS_FFMPEG:
        return data
    sig = hashlib.sha1(data).hexdigest()[:16]
    os.makedirs(ENCODE_DIR, exist_ok=True)
    path = os.path.join(ENCODE_DIR, f"{sig}_{AUDIO_BITRATE}.mp3")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as f:
            return f.read()
    out = _ffmpeg(
        ["ffmpeg", "-v", "error", "-i", "pipe:0",
         "-codec:a", "libmp3lame", "-b:a", AUDIO_BITRATE,
         "-ar", "24000", "-ac", "1", "-f", "mp3", "pipe:1"],
        data,
    )
    if not out:
        print("[提示] 音频重编码失败，本条使用原始码率。")
        return data
    with open(path, "wb") as f:
        f.write(out)
    return out


def optimize_bg(path: str) -> bytes:
    """背景图缩放到 BG_MAX_WIDTH，插画类型几乎无视觉损失。结果按文件大小+修改时间缓存。"""
    with open(path, "rb") as f:
        raw = f.read()
    if not HAS_FFMPEG:
        return raw
    os.makedirs(ENCODE_DIR, exist_ok=True)
    out_path = os.path.join(ENCODE_DIR, f"bg_{BG_MAX_WIDTH}.jpg")
    src_sig = f"{len(raw)}_{os.path.getmtime(path):.0f}"
    sig_path = out_path + ".sig"
    if os.path.exists(out_path) and os.path.exists(sig_path):
        with open(sig_path, "r", encoding="utf-8") as f:
            if f.read().strip() == src_sig:
                with open(out_path, "rb") as f:
                    return f.read()
    out = _ffmpeg(
        ["ffmpeg", "-v", "error", "-i", path,
         "-vf", f"scale={BG_MAX_WIDTH}:-2:flags=lanczos",
         "-q:v", "3", "-f", "image2pipe", "-vcodec", "mjpeg", "pipe:1"]
    )
    if not out:
        return raw
    with open(out_path, "wb") as f:
        f.write(out)
    with open(sig_path, "w", encoding="utf-8") as f:
        f.write(src_sig)
    return out


async def synth_raw(key: str, text: str, retries: int = 4) -> bytes:
    """调用 edge-tts 合成一条语音；网络抖动时自动重试（微软接口偶尔会拒连）。"""
    prefix = key.split("_")[0]
    voice, rate, pitch = VOICE_MAP.get(prefix, VOICE_MAP["god"])
    last_err = None
    for attempt in range(retries):
        try:
            communicate = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
            chunks = bytearray()
            async for chunk in communicate.stream():
                if chunk["type"] == "audio":
                    chunks.extend(chunk["data"])
            if chunks:
                return bytes(chunks)
            last_err = RuntimeError("没有收到音频数据")
        except Exception as e:
            last_err = e
        if attempt < retries - 1:
            wait = 2 + attempt * 2
            print(f"    [重试 {attempt + 1}/{retries - 1}] {key}: {type(last_err).__name__}，{wait}s 后再试")
            await asyncio.sleep(wait)
    raise last_err


async def synth_one(key: str, text: str) -> str:
    prefix = key.split("_")[0]
    voice, rate, pitch = VOICE_MAP.get(prefix, VOICE_MAP["god"])
    communicate = edge_tts.Communicate(text, voice=voice, rate=rate, pitch=pitch)
    chunks = bytearray()
    async for chunk in communicate.stream():
        if chunk["type"] == "audio":
            chunks.extend(chunk["data"])
    b64 = base64.b64encode(bytes(chunks)).decode("ascii")
    return f"data:audio/mpeg;base64,{b64}"


# ---- 音频缓存：只改 CSS / 逻辑时，改完 2 秒就能出新成品，不必重等语音合成 ----
CACHE_DIR = ".audio_cache"


def cache_file(key: str, text: str) -> str:
    prefix = key.split("_")[0]
    voice, rate, pitch = VOICE_MAP.get(prefix, VOICE_MAP["god"])
    sig = hashlib.sha1(f"{voice}|{rate}|{pitch}|{text}".encode("utf-8")).hexdigest()[:16]
    os.makedirs(CACHE_DIR, exist_ok=True)
    return os.path.join(CACHE_DIR, f"{key}_{sig}.mp3")


async def synth_cached(key: str, text: str) -> str:
    path = cache_file(key, text)
    if os.path.exists(path) and os.path.getsize(path) > 0:
        with open(path, "rb") as f:
            data = f.read()
        return "data:audio/mpeg;base64," + base64.b64encode(optimize_mp3(data)).decode("ascii")

    chunks = await synth_raw(key, text)
    with open(path, "wb") as f:
        f.write(chunks)
    return "data:audio/mpeg;base64," + base64.b64encode(optimize_mp3(chunks)).decode("ascii")


def parse_html_voice_lines(html: str) -> dict:
    """把模板里 JS 的 VOICE_LINES 解析出来，用于和本脚本的台词库比对。"""
    m = re.search(r"const VOICE_LINES\s*=\s*\{(.*?)\n\};", html, re.S)
    if not m:
        return {}
    body = m.group(1)
    lines = {}
    for km in re.finditer(r"(\w+)\s*:\s*\"((?:[^\"\\]|\\.)*)\"", body):
        lines[km.group(1)] = km.group(2)
    return lines


def check_voice_consistency(html: str) -> bool:
    """台词库有 PY 和 HTML 两份，必须一致，否则语音和字幕会错位。"""
    html_lines = parse_html_voice_lines(html)
    if not html_lines:
        print("[警告] 没能在模板里解析到 VOICE_LINES，跳过一致性检查。")
        return True

    missing = [k for k in VOICE_LINES if k not in html_lines]
    extra = [k for k in html_lines if k not in VOICE_LINES]
    mismatch = [k for k in VOICE_LINES if k in html_lines and html_lines[k] != VOICE_LINES[k]]

    ok = not (missing or extra or mismatch)
    if missing:
        print(f"[不一致] 模板缺少台词键：{', '.join(missing)}")
    if extra:
        print(f"[不一致] 模板多出台词键：{', '.join(extra)}")
    if mismatch:
        for k in mismatch:
            print(f"[不一致] {k}\n   py  : {VOICE_LINES[k]}\n   html: {html_lines[k]}")
    if ok:
        print(f"[OK] 台词库一致，共 {len(VOICE_LINES)} 条（py = html）。")
    else:
        print("[提示] 请先把两边台词改成完全一致，再重新打包。")
    return ok


def sync_html_voice_lines():
    """把本脚本的台词库写回模板，模板从此不用手工维护第二份。"""
    with open(TEMPLATE_HTML, "r", encoding="utf-8") as f:
        html = f.read()
    m = re.search(r"const VOICE_LINES\s*=\s*\{.*?\n\};", html, re.S)
    if not m:
        print("模板里找不到 VOICE_LINES，无法同步。")
        return False
    body = ",\n".join(f"  {k}: {json.dumps(v, ensure_ascii=False)}" for k, v in VOICE_LINES.items())
    block = "const VOICE_LINES = {\n" + body + "\n};"
    html = html[:m.start()] + block + html[m.end():]
    with open(TEMPLATE_HTML, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"[OK] 已把 {len(VOICE_LINES)} 条台词同步进模板：{TEMPLATE_HTML}")
    return True


async def warm_cache_from_output():
    """从已有的成品里把内嵌音频拆出来存进缓存，避免重复合成。"""
    if not os.path.exists(OUTPUT_HTML):
        print(f"找不到 {OUTPUT_HTML}，无法预热缓存。")
        return
    with open(OUTPUT_HTML, "r", encoding="utf-8") as f:
        html = f.read()
    m = re.search(r"const EMBEDDED_AUDIO = (\{.*?\});\n", html, re.S)
    if not m:
        print("成品里没找到内嵌音频。")
        return
    data = json.loads(m.group(1))
    hit = 0
    for key, text in VOICE_LINES.items():
        url = data.get(key)
        if not url or "," not in url:
            continue
        path = cache_file(key, text)
        if os.path.exists(path):
            hit += 1
            continue
        with open(path, "wb") as f:
            f.write(base64.b64decode(url.split(",", 1)[1]))
        hit += 1
    print(f"缓存预热完成：{hit}/{len(VOICE_LINES)} 条，目录 {CACHE_DIR}/")


def site_head_block() -> str:
    return (
        "<!-- 线上版图标：iOS 添加到主屏幕只认真实文件，data: URI 会被忽略 -->\n"
        '<link rel="apple-touch-icon" sizes="180x180" href="icons/apple-touch-icon.png">\n'
        '<link rel="apple-touch-icon" sizes="192x192" href="icons/icon-192.png">\n'
        '<link rel="apple-touch-icon" sizes="512x512" href="icons/icon-512.png">\n'
        '<link rel="manifest" href="manifest.webmanifest">\n'
        '<meta name="theme-color" content="#0d1730">'
    )


def sync_site():
    """把成品同步到 site/，并把内联图标换成真实文件（线上版专用差异，由脚本生成，不手改）。"""
    if not os.path.isdir(SITE_DIR):
        print(f"[站点] 找不到 {SITE_DIR}，跳过同步。")
        return

    with open(OUTPUT_HTML, "r", encoding="utf-8") as f:
        html = f.read()

    inline_marker = '<link rel="apple-touch-icon" sizes="180x180" href="data:image/png;base64,'
    hits = [ln for ln in html.splitlines() if ln.startswith(inline_marker)]
    if len(hits) != 1:
        print(f"[站点] 图标注入失败：成品里应恰好有 1 行内联 apple-touch-icon，实际 {len(hits)} 行。")
        sys.exit(1)

    site_html = html.replace(hits[0], site_head_block(), 1)
    if 'href="icons/apple-touch-icon.png"' not in site_html or inline_marker in site_html:
        print("[站点] 图标注入失败：替换后校验不通过。")
        sys.exit(1)

    with open(os.path.join(SITE_DIR, "index.html"), "w", encoding="utf-8") as f:
        f.write(site_html)

    icons_dst = os.path.join(SITE_DIR, "icons")
    os.makedirs(icons_dst, exist_ok=True)
    for name in SITE_ICONS:
        src = os.path.join(ICON_SRC_DIR, name)
        if not os.path.exists(src):
            print(f"[站点] 缺少图标源文件 {src}，无法发布。")
            sys.exit(1)
        shutil.copyfile(src, os.path.join(icons_dst, name))

    manifest = {
        "name": "星月森林狼人杀",
        "short_name": "星月狼人杀",
        "description": "6 只森林小动物陪你玩狼人杀，全程语音，不识字也能玩。",
        "start_url": "./",
        "scope": "./",
        "display": "fullscreen",
        "orientation": "landscape",
        "background_color": "#0d1730",
        "theme_color": "#0d1730",
        "icons": [
            {"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    with open(os.path.join(SITE_DIR, "manifest.webmanifest"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)
        f.write("\n")

    src_dir = os.path.join(SITE_DIR, "source")
    os.makedirs(src_dir, exist_ok=True)
    for name in SITE_SOURCE:
        if os.path.exists(name):
            shutil.copyfile(name, os.path.join(src_dir, name))

    size_mb = os.path.getsize(os.path.join(SITE_DIR, "index.html")) / (1024 * 1024)
    print(f"[站点] 已同步 site/index.html（{size_mb:.2f} MB）+ {len(SITE_ICONS)} 个图标 + manifest。")


async def main():
    if "--warm" in sys.argv:
        await warm_cache_from_output()
        return

    if "--sync" in sys.argv:
        sync_html_voice_lines()
        return

    if not os.path.exists(TEMPLATE_HTML):
        print(f"找不到 {TEMPLATE_HTML}，请确认它和脚本在同一个文件夹里。")
        sys.exit(1)

    with open(TEMPLATE_HTML, "r", encoding="utf-8") as f:
        html = f.read()

    if not check_voice_consistency(html):
        sys.exit(1)

    # 1. 嵌入背景图（自动缩放以缩小体积；加 --hq-bg 可保留原图）
    bg_raw_len = 0
    if os.path.exists(BG_IMAGE):
        if "--hq-bg" in sys.argv:
            with open(BG_IMAGE, "rb") as img_f:
                img_bytes = img_f.read()
        else:
            img_bytes = optimize_bg(BG_IMAGE)
        bg_raw_len = len(img_bytes)
        img_b64 = base64.b64encode(img_bytes).decode("ascii")
        bg_data_url = f"data:image/jpeg;base64,{img_b64}"
        # 只替换「声明行」，不做全文替换：判断代码里若也出现同名占位符，
        # 全文替换会把它一起改掉，导致判断永远为假（背景全黑的元凶）。
        before = html
        html = html.replace('const EMBEDDED_BG = "__EMBEDDED_BG__";', f'const EMBEDDED_BG = "{bg_data_url}";')
        if html == before:
            print("[错误] 模板里没找到背景声明行，注入失败。")
            sys.exit(1)
        if "__EMBEDDED_BG__" in html:
            print("[错误] 模板里还有其它 __EMBEDDED_BG__ 占位符，请检查判断逻辑。")
            sys.exit(1)
        print(f"[OK] 已嵌入背景图：{BG_IMAGE}（{len(img_bytes)/1024:.0f} KB）")
    else:
        print(f"[提示] 当前目录未找到 {BG_IMAGE}，将保留默认外部加载模式。")

    # 2. 批量合成拟人语音并嵌入（命中缓存则秒过）
    audio_dict = {}
    total = len(VOICE_LINES)
    for idx, (key, text) in enumerate(VOICE_LINES.items(), 1):
        cached = os.path.exists(cache_file(key, text))
        print(f"[{idx}/{total}] {'缓存命中' if cached else '正在合成'}：{key} ...")
        audio_dict[key] = await synth_cached(key, text)

    html = html.replace("__EMBEDDED_AUDIO__", json.dumps(audio_dict, ensure_ascii=False))

    with open(OUTPUT_HTML, "w", encoding="utf-8") as out_f:
        out_f.write(html)

    # 成品自检：挡在交付之前，别让"背景全黑"这种事再流出去
    check = open(OUTPUT_HTML, encoding="utf-8").read()
    problems = []
    if "__EMBEDDED_" in check:
        problems.append("还有未替换的占位符")
    if 'startsWith("data:image")' not in check:
        problems.append("背景判断逻辑被破坏")
    if check.count('const EMBEDDED_BG = "data:image/jpeg;base64,') != 1:
        problems.append("背景数据未正确写入")
    if check.count("const EMBEDDED_AUDIO = {") != 1:
        problems.append("音频数据未正确写入")
    if problems:
        print("[自检失败] " + "；".join(problems))
        sys.exit(1)
    print("[自检通过] 占位符已清空、背景与音频均已内联。")
    audio_bytes = sum(len(v) * 0.75 for v in audio_dict.values())
    size_mb = os.path.getsize(OUTPUT_HTML) / (1024 * 1024)
    print(f"\n打包完成！已生成：{OUTPUT_HTML}（约 {size_mb:.2f} MB）")
    print(f"  内嵌音频 {len(audio_dict)} 条 / {audio_bytes/1024/1024:.2f} MB · 背景图 {bg_raw_len/1024:.0f} KB")
    if not HAS_FFMPEG:
        print("  [提示] 没装 ffmpeg，本次未做体积压缩：brew install ffmpeg 后可再省约一半。")

    # --site：顺手同步线上版（site/index.html + icons/ + manifest），一条命令出可发布目录
    if "--site" in sys.argv:
        sync_site()
        print("  直接发布：cd ../site && git add -A && git commit -m 'update' && git push")
    print("现在可以直接在浏览器打开，或上传到 Cloudflare Pages / Netlify Drop 在 iPad 全屏畅玩！")


if __name__ == "__main__":
    asyncio.run(main())
