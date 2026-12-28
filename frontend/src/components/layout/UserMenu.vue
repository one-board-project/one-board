<script setup lang="ts">
import { computed } from 'vue'
import { useRouter } from 'vue-router'

import { Avatar, AvatarFallback } from '@/components/ui/avatar'
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from '@/components/ui/dropdown-menu'
import { useAuthStore } from '@/stores/auth'

const auth = useAuthStore()
const router = useRouter()

/** Initials of the pseudonym, never the real name: "teal_finch25" gives "TF". */
const initials = computed(() =>
  (auth.user?.pseudonym ?? '')
    .split(/[_\s]+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((word) => word[0]?.toUpperCase())
    .join(''),
)

async function signOut() {
  await auth.signOut()
  await router.push({ name: 'sign-in' })
}
</script>

<template>
  <DropdownMenu v-if="auth.user">
    <DropdownMenuTrigger
      class="relative rounded-full after:absolute after:-inset-[3px]"
      aria-label="Account menu"
    >
      <Avatar class="size-[38px] border border-link">
        <AvatarFallback class="bg-primary font-display text-sm font-bold text-primary-foreground">
          {{ initials }}
        </AvatarFallback>
      </Avatar>
    </DropdownMenuTrigger>
    <DropdownMenuContent align="end" class="min-w-52">
      <DropdownMenuLabel>@{{ auth.user.pseudonym }}</DropdownMenuLabel>
      <DropdownMenuSeparator />
      <DropdownMenuItem @select="signOut">Sign out</DropdownMenuItem>
    </DropdownMenuContent>
  </DropdownMenu>
</template>
