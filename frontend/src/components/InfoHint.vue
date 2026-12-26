<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref, useId } from 'vue'

defineProps<{ label: string; text: string }>()

const id = useId()
const trigger = ref<HTMLButtonElement | null>(null)
const panel = ref<HTMLElement | null>(null)
const open = ref(false)
const left = ref(0)
const top = ref(0)
const positioned = ref(false)
let pinned = false
let closeTimer: ReturnType<typeof setTimeout> | undefined

function cancelClose(): void {
  if (closeTimer !== undefined) clearTimeout(closeTimer)
  closeTimer = undefined
}

// The panel is teleported out of cards, so it never gets clipped by their
// boundaries or expands the layout. Clamp it to the visible viewport.
function position(): void {
  if (!open.value || !trigger.value || !panel.value) return
  const anchor = trigger.value.getBoundingClientRect()
  if (anchor.bottom < 0 || anchor.top > window.innerHeight) {
    close()
    return
  }
  const box = panel.value.getBoundingClientRect()
  const margin = 10
  const gap = 6
  left.value = Math.max(margin, Math.min(
    anchor.left + (anchor.width - box.width) / 2,
    document.documentElement.clientWidth - box.width - margin,
  ))
  const below = anchor.bottom + gap
  const above = anchor.top - box.height - gap
  const preferred = below + box.height <= window.innerHeight - margin ? below : above
  top.value = Math.max(margin, Math.min(preferred, window.innerHeight - box.height - margin))
  positioned.value = true
}

function show(): void {
  cancelClose()
  open.value = true
  void nextTick(position)
}

function close(): void {
  cancelClose()
  open.value = false
  positioned.value = false
  pinned = false
}

function scheduleClose(): void {
  cancelClose()
  if (pinned || trigger.value?.matches(':focus-visible')) return
  closeTimer = setTimeout(close, 180)
}

function onEnter(event: PointerEvent): void {
  if (event.pointerType !== 'touch') show()
}

function onFocus(): void {
  if (trigger.value?.matches(':focus-visible')) show()
}

function toggle(): void {
  if (pinned) {
    close()
  } else {
    pinned = true
    show()
  }
}

function onOutside(event: PointerEvent): void {
  if (!open.value) return
  const target = event.target as Node | null
  if (target && !trigger.value?.contains(target) && !panel.value?.contains(target)) close()
}

function onKeydown(event: KeyboardEvent): void {
  if (open.value && event.key === 'Escape') close()
}

onMounted(() => {
  document.addEventListener('pointerdown', onOutside)
  document.addEventListener('keydown', onKeydown)
  window.addEventListener('resize', position)
  window.addEventListener('scroll', position, true)
})

onBeforeUnmount(() => {
  close()
  document.removeEventListener('pointerdown', onOutside)
  document.removeEventListener('keydown', onKeydown)
  window.removeEventListener('resize', position)
  window.removeEventListener('scroll', position, true)
})
</script>

<template>
  <button
    ref="trigger"
    class="info-hint-trigger"
    type="button"
    :aria-label="'Подсказка: ' + label"
    :aria-expanded="open"
    :aria-describedby="id"
    @pointerenter="onEnter"
    @pointerleave="scheduleClose"
    @focus="onFocus"
    @blur="close"
    @click="toggle"
  ><span aria-hidden="true">?</span></button>
  <Teleport to="body">
    <div
      v-show="open"
      :id="id"
      ref="panel"
      role="tooltip"
      class="info-hint-panel"
      :style="{ left: left + 'px', top: top + 'px', visibility: positioned ? 'visible' : 'hidden' }"
      @pointerenter="cancelClose"
      @pointerleave="scheduleClose"
    >{{ text }}</div>
  </Teleport>
</template>

<style scoped>
.info-hint-trigger {
  display: inline-grid;
  place-items: center;
  flex: 0 0 28px;
  width: 28px;
  height: 28px;
  margin: 0;
  padding: 3px;
  border: 0;
  border-radius: 4px;
  color: #355d43;
  background: transparent;
  cursor: pointer;
  vertical-align: middle;
}
.info-hint-trigger span {
  display: grid;
  place-items: center;
  width: 21px;
  height: 21px;
  border: 1px solid #769a80;
  border-radius: 3px;
  background: #e7f2e3;
  font-size: 16px;
  line-height: 1;
  box-shadow: 0 1px #a6c2a8;
}
.info-hint-trigger:hover span,
.info-hint-trigger[aria-expanded="true"] span { background: #bfe4c3; }
.info-hint-trigger:focus-visible { outline: 2px solid #387a4c; outline-offset: 2px; }
.info-hint-panel {
  position: fixed;
  z-index: 1000;
  width: max-content;
  max-width: min(320px, calc(100vw - 20px));
  max-height: calc(100vh - 20px);
  overflow: auto;
  padding: 12px 14px;
  border: 2px solid #769a80;
  border-radius: 4px;
  color: #274c34;
  background: #fcfaf2;
  box-shadow: 0 4px 0 #7da48755, 0 5px 16px #274c3426;
  font-size: 16px;
  line-height: 1.5;
  overflow-wrap: anywhere;
}
@media (pointer: coarse) {
  .info-hint-trigger { width: 36px; height: 36px; flex-basis: 36px; }
}
</style>
