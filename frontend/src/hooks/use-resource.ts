"use client";

import { useCallback, useEffect, useEffectEvent, useState } from "react";
import { toApiError, type ApiError } from "@/lib/api/errors";

interface Snapshot<T> {
  key: string | null;
  data?: T;
  error?: ApiError;
}

export interface Resource<T> {
  data: T | undefined;
  error: ApiError | undefined;
  loading: boolean;
  /** Tải lại, vẫn giữ dữ liệu cũ trên màn hình trong lúc chờ. */
  reload: () => void;
  /** Thay dữ liệu tại chỗ sau khi lưu thành công, khỏi phải tải lại. */
  replace: (data: T) => void;
}

/**
 * Tải dữ liệu theo `key`: đổi key thì tải lại và bỏ kết quả của lần tải trước. `key = null` là chưa cần tải.
 */
export function useResource<T>(key: string | null, load: () => Promise<T>): Resource<T> {
  const [snapshot, setSnapshot] = useState<Snapshot<T>>({ key: null });
  const [version, setVersion] = useState(0);
  const run = useEffectEvent(load);

  useEffect(() => {
    if (key === null) return;
    let active = true;
    run().then(
      (data) => active && setSnapshot({ key, data }),
      (error: unknown) => active && setSnapshot({ key, error: toApiError(error) }),
    );
    return () => {
      active = false;
    };
  }, [key, version]);

  const current = snapshot.key === key ? snapshot : undefined;
  return {
    data: current?.data,
    error: current?.error,
    loading: key !== null && !current,
    reload: useCallback(() => setVersion((v) => v + 1), []),
    replace: useCallback((data: T) => setSnapshot({ key, data }), [key]),
  };
}
