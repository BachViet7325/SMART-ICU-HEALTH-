# Sinh tu dong boi train_ai.py
def du_doan(t, hr):
    b = []
    if t <= 38.45:
        b.append("Nhiệt độ {} ≤ 38.45 °C".format(t))
        if hr <= 120.5:
            b.append("Nhịp tim {} ≤ 120.5 lần/phút".format(hr))
            if hr <= 49.5:
                b.append("Nhịp tim {} ≤ 49.5 lần/phút".format(hr))
                return 2, b
            else:
                b.append("Nhịp tim {} > 49.5 lần/phút".format(hr))
                if t <= 34.95:
                    b.append("Nhiệt độ {} ≤ 34.95 °C".format(t))
                    return 2, b
                else:
                    b.append("Nhiệt độ {} > 34.95 °C".format(t))
                    if hr <= 101.5:
                        b.append("Nhịp tim {} ≤ 101.5 lần/phút".format(hr))
                        if t <= 35.95:
                            b.append("Nhiệt độ {} ≤ 35.95 °C".format(t))
                            if hr <= 59.5:
                                b.append("Nhịp tim {} ≤ 59.5 lần/phút".format(hr))
                                return 2, b
                            else:
                                b.append("Nhịp tim {} > 59.5 lần/phút".format(hr))
                                if hr <= 100.5:
                                    b.append("Nhịp tim {} ≤ 100.5 lần/phút".format(hr))
                                    return 1, b
                                else:
                                    b.append("Nhịp tim {} > 100.5 lần/phút".format(hr))
                                    return 2, b
                        else:
                            b.append("Nhiệt độ {} > 35.95 °C".format(t))
                            if t <= 37.45:
                                b.append("Nhiệt độ {} ≤ 37.45 °C".format(t))
                                if hr <= 59.5:
                                    b.append("Nhịp tim {} ≤ 59.5 lần/phút".format(hr))
                                    return 1, b
                                else:
                                    b.append("Nhịp tim {} > 59.5 lần/phút".format(hr))
                                    return 0, b
                            else:
                                b.append("Nhiệt độ {} > 37.45 °C".format(t))
                                if hr <= 59.0:
                                    b.append("Nhịp tim {} ≤ 59.0 lần/phút".format(hr))
                                    return 2, b
                                else:
                                    b.append("Nhịp tim {} > 59.0 lần/phút".format(hr))
                                    return 1, b
                    else:
                        b.append("Nhịp tim {} > 101.5 lần/phút".format(hr))
                        if t <= 35.95:
                            b.append("Nhiệt độ {} ≤ 35.95 °C".format(t))
                            return 2, b
                        else:
                            b.append("Nhiệt độ {} > 35.95 °C".format(t))
                            if t <= 37.45:
                                b.append("Nhiệt độ {} ≤ 37.45 °C".format(t))
                                return 1, b
                            else:
                                b.append("Nhiệt độ {} > 37.45 °C".format(t))
                                return 2, b
        else:
            b.append("Nhịp tim {} > 120.5 lần/phút".format(hr))
            return 2, b
    else:
        b.append("Nhiệt độ {} > 38.45 °C".format(t))
        return 2, b