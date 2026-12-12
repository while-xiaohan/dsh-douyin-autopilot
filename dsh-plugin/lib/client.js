;(() => {
  // 大肥鱼抖音助手 · DSH 客户端半侧
  //
  // 两个入口：
  //  1) DSH 右侧栏的「抖音助手」标签页；
  //  2) 设置 →「抖音助手」分区。
  //
  // 面板用 iframe 直嵌本机 http://127.0.0.1:8765/（webapp.py 由 lib/index.js 拉起）。
  // 端口按 cordis.patch.yml 的 config.port 走，默认 8765。
  const PANEL_BASE = "http://127.0.0.1:8765/";

  function makeFactory() {
    return (require) => {
      const React = require("react");
      const h = React.createElement;
      const name = "dafeiyu-douyin-panel";
      const inject = ["slots", "sidebarRight", "betterSidebar"];
      const TAB_KIND = "dsh-douyin-autopilot:panel";

      let ctxRef = null;

      function rightSidebar() {
        return ctxRef && ctxRef.sidebarRight;
      }

      function openBrowserTab() {
        const right = rightSidebar();
        if (right && typeof right.openTab === "function") {
          try {
            right.openTab("browser", { params: { url: PANEL_BASE } });
            return true;
          } catch (err) {
            console.warn("[dsh-douyin-autopilot] 右侧栏 Browser 打不开：", err);
          }
        }
        return false;
      }

      function openExternal() {
        window.open(PANEL_BASE, "_blank", "noopener");
      }

      const buttonStyle = {
        fontSize: 12,
        padding: "3px 9px",
        borderRadius: 6,
        border: "1px solid rgba(128,128,128,.35)",
        background: "transparent",
        color: "inherit",
        cursor: "pointer",
        flex: "none",
      };

      function Panel(props) {
        const height = (props && props.height) || "100%";
        const minHeight = props && props.minHeight != null ? props.minHeight : 360;
        const [frameKey, setFrameKey] = React.useState(0);

        return h(
          "div",
          { style: { display: "flex", flexDirection: "column", height, minHeight, background: "#111", overflow: "hidden" } },
          h(
            "div",
            {
              style: {
                display: "flex",
                alignItems: "center",
                gap: 8,
                padding: "6px 10px",
                borderBottom: "1px solid rgba(128,128,128,.25)",
                flex: "none",
                color: "#ddd",
              },
            },
            h(
              "span",
              {
                style: {
                  fontSize: 12,
                  opacity: 0.75,
                  flex: 1,
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                },
              },
              "大肥鱼抖音助手 · 本机 " + PANEL_BASE
            ),
            h("button", { type: "button", title: "重新加载面板", style: buttonStyle, onClick: () => setFrameKey((k) => k + 1) }, "刷新"),
            h("button", { type: "button", title: "在右侧栏 Browser 标签打开", style: buttonStyle, onClick: openBrowserTab }, "Browser 打开"),
            h("button", { type: "button", title: "用系统浏览器打开", style: buttonStyle, onClick: openExternal }, "浏览器打开")
          ),
          h("iframe", {
            key: frameKey,
            src: PANEL_BASE,
            title: "大肥鱼抖音助手管理面板",
            allow: "autoplay; clipboard-read; clipboard-write",
            style: { border: 0, flex: 1, width: "100%", minHeight: 320, display: "block", background: "#111" },
          })
        );
      }

      function TabPanel() {
        return h(Panel, { height: "100%" });
      }

      function SettingsPanel() {
        return h(Panel, { height: "min(560px, calc(100vh - 180px))", minHeight: 0 });
      }

      function apply(ctx) {
        ctxRef = ctx;

        // 1) 设置页分区
        ctx.slots.inject("settings.section", () =>
          ctx.slots.register(
            { name: "settings.section", id: "dafeiyu-douyin-panel", order: 32, label: () => "抖音助手" },
            SettingsPanel
          )
        );

        // 2) 右侧栏标签页（注册但不自动弹出，避免一开 DSH 就占掉右半边）
        ctx.effect(() => {
          let dispose = null;
          try {
            dispose = ctx.betterSidebar.registerTab({
              id: TAB_KIND,
              title: "抖音助手",
              description: "大肥鱼抖音助手：挑视频、写评论、定时发",
              icon: (size) =>
                h(
                  "svg",
                  { viewBox: "0 0 24 24", width: size || 16, height: size || 16, fill: "none", "aria-hidden": true },
                  h("rect", {
                    x: 3.5,
                    y: 3.5,
                    width: 17,
                    height: 17,
                    rx: 5,
                    stroke: "currentColor",
                    strokeWidth: 1.6,
                  }),
                  h("path", {
                    d: "M7.2 8.6h9.6M8.6 12.2h7M8.6 15.8h4",
                    stroke: "currentColor",
                    strokeWidth: 1.6,
                    strokeLinecap: "round",
                  })
                ),
              single: true,
              component: () => h(TabPanel, {}),
            });
          } catch (err) {
            console.warn("[dsh-douyin-autopilot] 注册侧边栏标签失败：", err);
          }
          return () => {
            if (typeof dispose === "function") dispose();
          };
        }, "dsh-douyin-autopilot: right sidebar tab");
      }

      return { apply, inject, name };
    };
  }

  window.__ModuleLoader__.load({
    id: "dsh-douyin-autopilot",
    factory: makeFactory(),
  });
})();
