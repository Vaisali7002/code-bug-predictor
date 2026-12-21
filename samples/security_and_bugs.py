def add_user_role(user, roles=[]):
    roles.append("member")
    return user, roles


def connect_and_log(path):
    api_key = "sk_test_1234567890abcdef"
    f = open(path, "w")
    f.write(api_key)
    return True


def safe_average(nums):
    if not nums:
        return 0.0
    return sum(nums) / len(nums)
