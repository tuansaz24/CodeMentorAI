import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach } from "vitest";
import { resetMockDb } from "@/lib/mock/api";

// jsdom chưa cài showModal/close cho thẻ <dialog>, nên bổ sung bản tối giản đủ cho kiểm thử.
HTMLDialogElement.prototype.showModal ??= function showModal(this: HTMLDialogElement) {
  this.open = true;
};
HTMLDialogElement.prototype.close ??= function close(this: HTMLDialogElement) {
  this.open = false;
};

beforeEach(() => {
  window.localStorage.clear();
  window.sessionStorage.clear();
  resetMockDb();
});

afterEach(cleanup);
