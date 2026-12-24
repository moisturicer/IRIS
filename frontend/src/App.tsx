import { RouterProvider } from "react-router-dom";
import { router } from "@/router";
import { AuthBootstrap } from "@/components/auth/AuthBootstrap";
import { ToastContainer } from "@/components/ui/Toast";

export default function App() {
  return (
    <>
      <AuthBootstrap>
        <RouterProvider router={router} />
      </AuthBootstrap>
      {/* Outside the router so toasts survive page transitions. */}
      <ToastContainer />
    </>
  );
}
