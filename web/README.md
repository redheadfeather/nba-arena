# Web Frontend / Web 前端

NBA Arena 的静态前端

## English

Static frontend for NBA Arena.

### Structure

```
web/
├── index.html    # Main HTML entry point
├── css/
│   └── styles.css
└── js/
    └── app.js
```

### Development

The frontend is a static site served by the Flask backend. To make changes:

1. Edit `index.html`, `css/styles.css`, or `js/app.js`
2. Refresh the browser (Flask serves with `debug=True`)

### Features

- **Tab Navigation**: Switch between games and player views
- **Live Scores**: Real-time game data
- **Player Search**: Search any NBA player
- **Player Comparison**: Side-by-side comparison
- **Responsive Design**: Works on desktop and mobile

### API Integration

The frontend communicates with the backend via fetch API:

```javascript
// Fetch player stats
const response = await fetch(`/api/player/${playerName}`);
const { data } = await response.json();
```

---

## 中文

NBA Arena 的静态前端页面。

### 目录结构

```
web/
├── index.html    # 主页面入口
├── css/
│   └── styles.css
└── js/
    └── app.js
```

### 开发

前端是由 Flask 后端服务的静态站点。进行修改时：

1. 编辑 `index.html`、`css/styles.css` 或 `js/app.js`
2. 刷新浏览器（Flask 以 `debug=True` 模式运行）

### 功能

- **标签导航**：在比赛和球员视图间切换
- **实时比分**：实时比赛数据
- **球员搜索**：搜索任意 NBA 球员
- **球员对比**：并排对比两名球员
- **响应式设计**：兼容桌面和移动设备

### API 集成

前端通过 fetch API 与后端通信：

```javascript
// 获取球员数据
const response = await fetch(`/api/player/${playerName}`);
const { data } = await response.json();
```
