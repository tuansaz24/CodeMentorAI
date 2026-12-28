import { describe, expect, it, vi } from "vitest";
import { tokenStore } from "./token";

describe("tokenStore", () => {
  it("đăng xuất ở tab khác có hiệu lực ngay ở tab này", () => {
    tokenStore.set("abc");
    expect(tokenStore.get()).toBe("abc");
    window.localStorage.clear(); // tab khác vừa đăng xuất
    expect(tokenStore.get()).toBeNull();
  });

  it("vẫn giữ được phiên khi trình duyệt chặn localStorage", () => {
    const blocked = () => {
      throw new DOMException("bị chặn");
    };
    vi.spyOn(Storage.prototype, "getItem").mockImplementation(blocked);
    vi.spyOn(Storage.prototype, "setItem").mockImplementation(blocked);
    vi.spyOn(Storage.prototype, "removeItem").mockImplementation(blocked);
    tokenStore.set("abc");
    expect(tokenStore.get()).toBe("abc");
    tokenStore.clear();
    expect(tokenStore.get()).toBeNull();
  });
});
