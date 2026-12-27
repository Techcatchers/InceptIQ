import type { Metadata } from "next";
import { ProfilePage } from "@/features/profile/components/ProfilePage";

export const metadata: Metadata = { title: "Business profile · InceptIQ" };

export default function Page() {
  return <ProfilePage />;
}
