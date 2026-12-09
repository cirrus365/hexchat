/* HexChat
 * Copyright (C) 2015 Patrick Griffis.
 *
 * This program is free software; you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation; either version 2 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program; if not, write to the Free Software
 * Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA 02110-1301, USA
 */

#import <Foundation/Foundation.h>
#import <UserNotifications/UserNotifications.h>

void
notification_backend_show (const char *title, const char *text)
{
	@autoreleasepool {
		NSString *str_title = [NSString stringWithUTF8String:title];
		NSString *str_text = [NSString stringWithUTF8String:text];
		UNUserNotificationCenter *center = [UNUserNotificationCenter currentNotificationCenter];

		[center requestAuthorizationWithOptions:UNAuthorizationOptionAlert
			completionHandler:^(BOOL granted, NSError *error) {
				if (!granted || error)
					return;
				UNMutableNotificationContent *content = [[UNMutableNotificationContent alloc] init];
				content.title = str_title;
				content.body = str_text;
				UNNotificationRequest *request = [UNNotificationRequest
					requestWithIdentifier:[[NSUUID UUID] UUIDString]
					content:content trigger:nil];
				[center addNotificationRequest:request withCompletionHandler:nil];
				[content release];
			}];
	}
}

int
notification_backend_init (const char **error)
{
	if ([[NSBundle mainBundle] bundleIdentifier] == nil)
	{
		*error = "macOS notifications require an application bundle";
		return 0;
	}
	return 1;
}

void
notification_backend_deinit (void)
{
}

int
notification_backend_supported (void)
{
	return [[NSBundle mainBundle] bundleIdentifier] != nil;
}
