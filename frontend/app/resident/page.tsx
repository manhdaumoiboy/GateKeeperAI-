import type { Metadata } from "next";
import { ResidentChat } from "@/components/resident/ResidentChat";

export const metadata: Metadata = {
  title: "VKeeper Agent | Cư dân",
  description: "Tạo và quản lý mã vào cửa cho khách bằng VKeeper Agent.",
};

export default function ResidentPage() {
  return <ResidentChat />;
}
