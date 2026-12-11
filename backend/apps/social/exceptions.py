"""Domain errors raised by the social app."""

from apps.common.exceptions import DomainError


class SelfFriendRequestError(DomainError):
    status_code = 400
    code = "self_friend_request"
    default_message = "You cannot send a friend request to yourself."


class UserNotFoundError(DomainError):
    status_code = 404
    code = "user_not_found"
    default_message = "User not found."


class AlreadyFriendsError(DomainError):
    status_code = 409
    code = "already_friends"
    default_message = "You are already friends with this user."


class FriendRequestAlreadyExistsError(DomainError):
    status_code = 409
    code = "friend_request_exists"
    default_message = "A friend request already exists between these users."


class FriendRequestNotFoundError(DomainError):
    status_code = 404
    code = "friend_request_not_found"
    default_message = "Friend request not found."


class FriendRequestPermissionError(DomainError):
    status_code = 403
    code = "not_request_recipient"
    default_message = "Only the recipient can respond to this friend request."


class FriendRequestNotPendingError(DomainError):
    status_code = 409
    code = "friend_request_not_pending"
    default_message = "This friend request is no longer pending."
