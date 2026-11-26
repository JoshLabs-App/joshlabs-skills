# 8 大防恐怖谷高级同伴材质与提示词预设库

所有提示词默认生成 **1:1 正方形、纯平 `#FFFFFF` 背景、胸口以上半身居中、头顶与两侧预留充足白边**，保证内切进 `82dp` 圆窗或生成 iOS/Android 桌面图标时不贴边、不裁耳。

---

## 通用母本提示词骨架（Front Idle Base）

```text
Chest-up front-facing portrait of <CHARACTER_CONCEPT>.
Material & Craft: <MATERIAL_SPEC>.
Face: Minimalist, calm, warm expression — <FACE_SPEC>, no clutter.
Background: Pure solid flat white (#FFFFFF) background with generous white breathing margin around the head/ears so it fits cleanly inside an inscribed circle. No text, no logos, no border ring. Square 1:1.
```

## 通用工作态图生图骨架（3/4 Working on Mini Laptop — 必传 Front Idle 原图作参考）

```text
Using <IDLE_IMAGE_PATH> as the strict canonical character identity reference (keep 100% identical material, palette, facial features, and lighting), generate the Working Pose:
- Turned at a gentle 3/4 angle facing toward the viewer's right.
- Wearing cozy matching matte over-ear headphones.
- Both cute paws/hands resting/typing on the keyboard of a sleek blank minimalist silver mini laptop, looking warmly and attentively at the laptop screen.
- Pure solid flat white (#FFFFFF) background with generous white margin around head, headphones, and laptop so everything fits comfortably inside an inscribed circle.
```

---

## 13 套经过验证的材质与角色预设

| 预设代号 | 材质工艺（`MATERIAL_SPEC`） | 典型适用场景 | 代表角色提案 |
| :--- | :--- | :--- | :--- |
| `short-plush` | High-end designer short brushed wool-plush (`#EFE3D3` oatmeal fur + `#FAF5EE` cream face), designer plush-toy studio softbox GI | 财务助理、日常全能同事、习惯陪伴 | 暖奶油小水獭 |
| `needle-felt` | Handcrafted needle-felted coarse wool sculpture with visible cozy felted fibers, macro studio lighting | 知识学习、神学研读、夜间守护、审校审计 | 燕麦灰针毡小猫头鹰 |
| `matte-vinyl` | Smooth matte soft-touch designer vinyl figure (Pop-Mart / Apple Memoji tactile clay-vinyl with subtle warm SSS, zero fur strands) | 年轻现代工具、效率清单、电商与记账 | 暖杏焦糖微笑小柴犬 |
| `claymation` | Aardman-style hand-sculpted matte polymer claymation with soft artisan surface smoothness | 严肃可靠管家、日程统筹、工单追踪 | 墨蓝雪白定格黏土小企鹅 |
| `nordic-bot` | Satin-matte warm ceramic-white shell (`#F6F5F2`) + natural pale Scandinavian maple-wood ear caps (`#E2C7A4`) + curved charcoal visor (`#1E2024`) with warm glowing amber pill eyes | 工程计算、工业 CAD（如橱柜/电工）、开发者与极客工具 | 北欧白瓷配浅枫木微表情小机器人 |
| `amigurumi` | Hand-crocheted chunky cotton yarn amigurumi doll with clear neat knitted stitch loops | 语言学习（如英语陪练）、亲子成长、习惯养成 | 鼠尾草薄荷绿钩针小萌龙 |
| `storybook-watercolor` | Artisanal 2D picture-book illustration in soft hand-painted watercolor wash + colored-pencil strokes on cold-press cotton paper fading to pure `#FFFFFF` | 阅读、内容创作、播客、人文教育 | 绘本水彩赤陶橘小狐狸 |
| `silky-plush-kitten` | Ultra-fine silky bunny-fur plush (`#FCF9F2` milk-cream + `#EBAA6B` warm apricot patches) | 门店收银、招财账本、生活方式应用 | 奶油橘白极软兔绒招财小猫 |
| `boucle-hooded-sprite` | Cozy curly latte-oatmeal bouclé / sherpa fleece hood (`#DECBB4`) framing a smooth matte-velvet porcelain-cream face (`#FBF6EE`, no nose) | 跨品类通用原生 AI 同伴（不绑定具体动物物种） | 泰迪羊羔圈绒连帽小精灵 |
| `frosted-jade` | Smooth satin-frosted translucent milk-white jade / alabaster (`#F4F4F8`) with soft dreamy amethyst / lavender-violet subsurface inner glow (`#A875FF` → `#DEC9FF`, strictly zero yellow tint) | 高端极简工具、金融财富、AI 原生工作台（`presets/I-frosted-jade-spirit`） | 磨砂羊脂白玉紫光小灵珠 |
| `curly-teddy` | Classic soft curly golden-caramel plush fur (`#C89666`) with creamy-oatmeal muzzle (`#F7EFE2`) | 经典耐看全年龄段助手、白底高对比暖色 | 焦糖麦芽微卷毛泰迪小熊 |
| `washi-papercraft` | 3D tactile layered Japanese Echizen washi paper sculpture with visible handmade cotton fibers and crisp layered cut shadows | 文档办公、记账报表、出版与设计工具 | 手漉和纸微立体层叠小蓝雀 |
| `velvet-flocked` | Sylvanian-style ultra-fine matte velvet-flocked micro-suede collectible (`#C49A76`) with miniature tangerine accent | 高压人群减压助手、创业者「情绪稳定」财务同事 | 丝绒植绒头顶小橘子卡皮巴拉 |
