import math


def nuisance_avion(distance_h_m, altitude_m, speed_ms,
                   vent_ms, vent_direction_deg,
                   temp_c, humidity_pct,
                   home_direction_deg):
    # Distance 3D
    d = math.sqrt(distance_h_m ** 2 + altitude_m ** 2)

    # Niveau de référence
    L0 = 80  # dB à 1000 m
    d0 = 1000

    # Atténuation distance
    Ld = L0 - 20 * math.log10(d / d0)

    # Vent : projection dans la direction de l'observateur
    # Si vent pousse le son vers toi → +dB
    angle_diff = abs(vent_direction_deg - home_direction_deg)
    vent_factor = math.cos(math.radians(angle_diff))
    dL_vent = 10 * (vent_ms / speed_ms) * vent_factor

    # Température
    dL_temp = -0.1 * (temp_c - 15)

    # Humidité
    dL_hum = 0.05 * humidity_pct

    # Niveau final
    L_final = Ld + dL_vent + dL_temp + dL_hum

    return L_final
