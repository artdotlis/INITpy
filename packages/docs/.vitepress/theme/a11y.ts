// SPDX-FileCopyrightText: 2026 Artur Lissin
//
// SPDX-License-Identifier: Unlicense

import {
    defineComponent,
    h,
    onBeforeUnmount,
    onMounted,
    reactive,
    ref,
} from 'vue'

/**
 * The `A11yWidget` component adds an accessibility control to the VitePress
 * navbar. It is a Vue component (render function, no `.vue` file) so it is
 * injected through the `nav-bar-content-after` Layout slot and stays mounted
 * across route changes.
 *
 * The control is an icon button that opens a panel with three toggles — high
 * contrast, reduced motion, and a dyslexia-friendly font — mirroring the
 * reference implementation. Preferences persist in `localStorage`. The mode
 * rules are injected as a style tag once per page, and the fonts are
 * self-hosted via `@font-face` in `style.css`; nothing is loaded externally.
 */
const MODES: Array<{ id: string; label: string; explain: string }> = [
    {
        id: 'a11y-contrast',
        label: 'High contrast',
        explain: 'Enhance the contrast of the web page for better readability.',
    },
    {
        id: 'a11y-motion',
        label: 'Reduce motion',
        explain: 'Reduce motion and animations on the page.',
    },
    {
        id: 'a11y-dyslexia',
        label: 'Dyslexia mode',
        explain: 'Use a special font to increase readability for users with dyslexia.',
    },
]

/** Injects the accessibility mode styles once per page. */
function injectCss() {
    if (document.getElementById('a11y-style')) return
    const el = document.createElement('style')
    el.id = 'a11y-style'
    el.textContent = CSS
    document.head.appendChild(el)
}

/** Renders the navbar accessibility control (render function, no SFC). */
export const A11yWidget = defineComponent({
    name: 'A11yWidget',
    setup() {
        const KEY = 'initpy-a11y'
        const open = ref(false)
        const state = reactive<Record<string, boolean>>({})
        const wrapRef: { value: HTMLElement | null } = { value: null }
        const setWrap = (el: unknown) => {
            wrapRef.value = el as HTMLElement | null
        }

        const apply = () => {
            for (const m of MODES) {
                document.body.classList.toggle(`a11y-${m.id.split('-')[1]}`, !!state[m.id])
            }
            try {
                localStorage.setItem(KEY, JSON.stringify(state))
            } catch {
                // storage unavailable: ignore
            }
        }

        const onDocClick = (e: MouseEvent) => {
            if (open.value && !wrapRef.value?.contains(e.target as Node)) open.value = false
        }

        onMounted(() => {
            try {
                Object.assign(state, JSON.parse(localStorage.getItem(KEY) || '{}'))
            } catch {
                // corrupt storage: fall back to defaults
            }
            apply()
            injectCss()
            document.addEventListener('click', onDocClick)
        })
        onBeforeUnmount(() => {
            document.removeEventListener('click', onDocClick)
        })

        return () =>
            h(
                'div',
                {
                    class: 'a11y-wrap',
                    ref: setWrap,
                    onKeydown: (e: KeyboardEvent) => {
                        if (e.key === 'Escape') open.value = false
                    },
                },
                [
                    h(
                        'button',
                        {
                            type: 'button',
                            class: 'a11y-trigger',
                            id: 'a11y-trigger',
                            'aria-label': 'Accessibility options',
                            'aria-controls': 'a11y-panel',
                            'aria-expanded': String(open.value),
                            onClick: () => {
                                open.value = !open.value
                            },
                        },
                        [
                            // Phosphor `person-simple` glyph knocked out of a
                            // filled disc, the way the GitHub mark reads: solid
                            // `currentColor` shape, figure in negative space.
                            h(
                                'svg',
                                {
                                    viewBox: '0 0 24 24',
                                    'aria-hidden': 'true',
                                },
                                [
                                    h(
                                        'mask',
                                        { id: 'a11y-glyph-cut' },
                                        [
                                            h('rect', {
                                                width: 24,
                                                height: 24,
                                                fill: '#fff',
                                            }),
                                            h('path', {
                                                d: 'M128,80A32,32,0,1,0,96,48,32,32,0,0,0,128,80Zm0-48a16,16,0,1,1-16,16A16,16,0,0,1,128,32ZM230.86,132.12a8,8,0,0,1-11,2.74c-.35-.21-35.11-20.59-83.88-22.67V149l62,69.73a8,8,0,1,1-12,10.62L128,164,70,229.31a8,8,0,1,1-12-10.62L120,149V112.18c-49,2.08-83.52,22.46-83.88,22.68a8,8,0,1,1-8.23-13.72C29.6,120.11,70.45,96,128,96s98.4,24.11,100.12,25.14A8,8,0,0,1,230.86,132.12Z',
                                                fill: '#000',
                                                transform:
                                                    'translate(12 12) scale(0.068) translate(-128 -124)',
                                            }),
                                        ],
                                    ),
                                    h('circle', {
                                        cx: 12,
                                        cy: 12,
                                        r: 11.7,
                                        fill: 'currentColor',
                                        mask: 'url(#a11y-glyph-cut)',
                                    }),
                                ],
                            ),
                        ],
                    ),
                    h(
                        'div',
                        {
                            class: ['a11y-panel', { open: open.value }],
                            id: 'a11y-panel',
                            role: 'group',
                            'aria-label': 'Accessibility options',
                        },
                        [
                            h('div', { class: 'a11y-head' }, 'Accessibility'),
                            ...MODES.map((m) =>
                                h('div', { class: 'a11y-row', key: m.id }, [
                                    h('input', {
                                        type: 'checkbox',
                                        id: m.id,
                                        checked: !!state[m.id],
                                        'aria-describedby': `${m.id}-desc`,
                                        onChange: (e: Event) => {
                                            state[m.id] = (e.target as HTMLInputElement)
                                                .checked
                                            apply()
                                        },
                                    }),
                                    h('label', { htmlFor: m.id }, m.label),
                                    h('small', { id: `${m.id}-desc` }, m.explain),
                                ]),
                            ),
                        ],
                    ),
                ],
            )
    },
})

/** Accessibility control and mode rules, self-contained. */
const CSS = `
.a11y-wrap { position: relative; display: inline-flex; align-items: center; }
.a11y-trigger {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 2.25rem;
    height: 2.25rem;
    padding: 0;
    border: none;
    border-radius: 4px;
    background: transparent;
    color: var(--vp-c-text-2);
    cursor: pointer;
    transition: color 0.25s;
}
.a11y-trigger svg { width: 1.25rem; height: 1.25rem; }
.a11y-trigger:hover { color: var(--vp-c-text-1); }
.a11y-trigger[aria-expanded="true"] { color: var(--vp-c-brand-1); }

.a11y-panel {
    position: absolute;
    top: calc(100% + 0.5rem);
    right: 0;
    z-index: 40;
    display: none;
    width: 20rem;
    max-width: 90vw;
    padding: 0.9rem 1rem 1rem;
    border-radius: 8px;
    background: var(--vp-c-bg-elv);
    border: 1px solid var(--vp-c-divider);
    box-shadow: 0 4px 16px rgba(0,0,0,0.15);
}
.a11y-panel.open { display: block; }
.a11y-head {
    margin: 0 0 0.5rem;
    font-size: 0.8rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: var(--vp-c-text-2);
}
.a11y-row { display: grid; grid-template-columns: auto 1fr; gap: 0.15rem 0.55rem; align-items: start; margin-bottom: 0.7rem; }
.a11y-row input { margin-top: 0.2rem; }
.a11y-row label { font-size: 0.9rem; font-weight: 600; cursor: pointer; }
.a11y-row small { grid-column: 2; min-width: 0; white-space: normal; font-size: 0.75rem; line-height: 1.35; color: var(--vp-c-text-2); }

body.a11y-contrast {
    --vp-c-bg: #fff;
    --vp-c-bg-alt: #fff;
    --vp-c-bg-soft: #fff;
    --vp-c-bg-elv: #fff;
    --vp-c-text-1: #000;
    --vp-c-text-2: #1a1a1a;
    --vp-c-text-3: #333;
    --vp-c-border: #000;
    --vp-c-divider: #000;
    --vp-c-brand-1: #003a6e;
    --vp-c-brand-2: #003a6e;
    --vp-c-brand-3: #003a6e;
    --dd-accent: #003a6e;
    --dd-accent-hover: #002a4f;
}
.dark body.a11y-contrast {
    --vp-c-bg: #000;
    --vp-c-bg-alt: #0a0a0a;
    --vp-c-bg-soft: #0a0a0a;
    --vp-c-bg-elv: #0a0a0a;
    --vp-c-text-1: #fff;
    --vp-c-text-2: #f0f0f0;
    --vp-c-text-3: #ddd;
    --vp-c-border: #fff;
    --vp-c-divider: #fff;
    --vp-c-brand-1: #9fd2ff;
    --vp-c-brand-2: #9fd2ff;
    --vp-c-brand-3: #9fd2ff;
    --dd-accent: #9fd2ff;
    --dd-accent-hover: #c8e6ff;
}
body.a11y-contrast .vp-doc a { text-decoration: underline; }

body.a11y-motion *,
body.a11y-motion *::before,
body.a11y-motion *::after {
    animation: none !important;
    transition: none !important;
}

@media (prefers-reduced-motion: reduce) {
    *,
    *::before,
    *::after {
        animation: none !important;
        transition: none !important;
    }
}

body.a11y-dyslexia,
body.a11y-dyslexia .vp-doc,
body.a11y-dyslexia .VPNavBar,
body.a11y-dyslexia .VPSidebar {
    font-family: 'OpenDyslexic', 'Rubik', Roboto, Helvetica, Arial, sans-serif !important;
    letter-spacing: 0.03em;
    word-spacing: 0.12em;
    line-height: 1.8;
}
`
