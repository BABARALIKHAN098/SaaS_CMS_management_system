import { useEffect } from "react";

export function useWarnOnLeave(dirty: boolean) {
  useEffect(() => {
    if (!dirty) return;
    function warn(event: BeforeUnloadEvent) {
      event.preventDefault();
      event.returnValue = true;
    }
    function leaving(event: MouseEvent) {
      if (!(event.target instanceof Element)) return;
      const exit = event.target.closest("a[href], [role=menuitem]");
      if (exit && !window.confirm("Leave without saving the changes?")) {
        event.preventDefault();
        event.stopPropagation();
      }
    }
    let restoring = false;
    function back(event: PopStateEvent) {
      if (restoring) {
        restoring = false;
        event.stopImmediatePropagation();
        return;
      }
      if (!window.confirm("Discard unsaved changes?")) {
        event.stopImmediatePropagation();
        restoring = true;
        history.go(1);
      }
    }
    window.addEventListener("beforeunload", warn);
    document.addEventListener("click", leaving, true);
    window.addEventListener("popstate", back, true);
    return () => {
      window.removeEventListener("beforeunload", warn);
      document.removeEventListener("click", leaving, true);
      window.removeEventListener("popstate", back, true);
    };
  }, [dirty]);
}

