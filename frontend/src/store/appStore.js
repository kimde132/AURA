/**
 * appStore — cross-cutting (theme / lang)
 * ─────────────────────────────────────────────────────────────
 * 모든 페이지에서 공유하는 글로벌 상태.
 *  - theme: DHL 단일 (변형은 Post-MVP)
 *  - lang:  i18n 엔진과 양방향 동기화
 */

import { createStore } from '../core/createStore.js';
import {
  initI18n,
  getLang,
  setLang as setI18nLang,
  subscribe as subscribeI18n,
} from '../core/i18n/index.js';

const inner = createStore({
  theme: 'dhl',
  lang:  'en',
});

/**
 * 부팅 시 1회 호출 — i18n localStorage 복원 + store 동기화
 */
function init() {
  initI18n();                                    // localStorage에서 lang 복원
  inner.setState({ lang: getLang() });

  // i18n setLang 호출 시 store도 동기화 (양방향 sync)
  subscribeI18n((newLang) => {
    if (inner.getState().lang !== newLang) {
      inner.setState({ lang: newLang });
    }
  });
}

/**
 * 언어 변경 — i18n 엔진 갱신 + 모든 i18n 구독자에게 통지
 */
function setLang(lang) {
  setI18nLang(lang);
  // subscribeI18n 콜백이 자동으로 inner.setState 처리
}

export const appStore = {
  subscribe: inner.subscribe,
  getState:  inner.getState,
  init,
  setLang,
};
