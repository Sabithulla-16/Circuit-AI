import React from "react";
import { cn } from "@/lib/utils";

interface BrandLogoProps {
  size?: number;
  className?: string;
}

export const BrandLogo: React.FC<BrandLogoProps> = ({ size = 32, className }) => (
  <img
    src="/logo.svg"
    alt="Prompt-to-Circuit AI"
    width={size}
    height={size}
    className={cn("shrink-0 rounded-lg select-none", className)}
    draggable={false}
  />
);
