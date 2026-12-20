def calculate_total(price, qty):
    return price * qty


def process_order(user, items, discount, coupon, flag, retry=True):
    try:
        if user:
            for item in items:
                if item > 0:
                    if discount:
                        if coupon:
                            return item - discount
        return 0
    except:
        return -1
