<!--
SPDX-FileCopyrightText: 2026 Artur Lissin

SPDX-License-Identifier: Unlicense
-->

<script setup lang="ts">
import { onBeforeUnmount, onMounted, reactive, ref } from 'vue';
import { PhPersonSimple } from '@phosphor-icons/vue';

/**
 * The `A11yWidget` component adds an accessibility control to the VitePress
 * navbar. It is injected through the `nav-bar-content-after` Layout slot and
 * stays mounted across route changes.
 *
 * The control is an icon button that opens a panel with three toggles — high
 * contrast, reduced motion, and a dyslexia-friendly font — mirroring the
 * reference implementation. Preferences persist in `localStorage`. The mode
 * rules and the fonts live in `style.css`; nothing is loaded externally.
 */

/** The three accessibility modes, shown as panel rows. */
const MODES = [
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
] as const;

/** `localStorage` key holding the enabled-mode map. */
const KEY = 'initpy-a11y';

/** Whether the panel is open. */
const open = ref(false);

/** Currently enabled modes, keyed by mode id. */
const state = reactive<Record<string, boolean>>(
    Object.fromEntries(MODES.map((m) => [m.id, false]))
);

/** Widget root, used for the outside-click check. */
const wrap = ref<HTMLElement | null>(null);

/** Everything the panel can toggle, for honouring only known keys. */
const KNOWN = new Set<string>(MODES.map((m) => m.id));

/** Applies the enabled modes to the page and stores them. */
function apply() {
    for (const m of MODES) {
        document.body.classList.toggle(m.id, !!state[m.id]);
    }
    try {
        localStorage.setItem(KEY, JSON.stringify(state));
    } catch {
        // storage unavailable: ignore
    }
}

/** Closes the panel on clicks outside the widget. */
function onDocClick(e: MouseEvent) {
    if (open.value && !wrap.value?.contains(e.target as Node)) open.value = false;
}

onMounted(() => {
    try {
        const saved = JSON.parse(localStorage.getItem(KEY) || '{}');
        // Only known mode ids are copied: the payload is user-writable.
        for (const [k, v] of Object.entries(saved)) {
            if (KNOWN.has(k) && typeof v === 'boolean') state[k] = v;
        }
    } catch {
        // corrupt storage: fall back to defaults
    }
    apply();
    document.addEventListener('click', onDocClick);
});

onBeforeUnmount(() => {
    document.removeEventListener('click', onDocClick);
});
</script>

<template>
    <div ref="wrap" class="a11y-wrap" @keydown.escape="open = false">
        <button
            type="button"
            class="a11y-trigger"
            id="a11y-trigger"
            aria-label="Accessibility options"
            aria-controls="a11y-panel"
            :aria-expanded="open ? 'true' : 'false'"
            @click="open = !open"
        >
            <PhPersonSimple weight="regular" />
        </button>
        <div
            class="a11y-panel"
            :class="{ open }"
            id="a11y-panel"
            role="group"
            aria-label="Accessibility options"
        >
            <div class="a11y-head">Accessibility</div>
            <div v-for="m in MODES" :key="m.id" class="a11y-row">
                <input
                    type="checkbox"
                    :id="m.id"
                    v-model="state[m.id]"
                    :aria-describedby="`${m.id}-desc`"
                    @change="apply()"
                />
                <label :for="m.id">{{ m.label }}</label>
                <small :id="`${m.id}-desc`">{{ m.explain }}</small>
            </div>
        </div>
    </div>
</template>
