"use client";

import React, { useState, useRef, useEffect } from "react";
import { 
  Upload, 
  FileText, 
  Sparkles, 
  TrendingUp, 
  Send, 
  RefreshCw, 
  PieChart, 
  Activity, 
  DollarSign, 
  Utensils, 
  Search, 
  ChevronLeft, 
  ChevronRight, 
  CheckCircle,
  AlertCircle,
  Award,
  Zap,
  Mail
} from "lucide-react";
import UserProfile from "@/components/auth/user-profile";
import { useSession } from "next-auth/react";
import ConnectGmailButton from "@/components/gmail/connect-gmail-button";
import OrderEmailImportCard from "@/components/orders/order-email-import-card";
import OrderEmailTable from "@/components/orders/order-email-table";
import { API_BASE } from "@/app/config";

// Nutritionist-Driven Mock Data
const MOCK_PROFILE = {
  total_spend: 18450.00,
  total_orders: 46,
  avg_order_value: 401.09,
  health_score: 72,
  protein_score: 64,
  healthy_unhealthy_ratio: {
    healthy: 65,
    unhealthy: 35
  },
  category_distribution: {
    "Healthy": 12,
    "High Protein": 14,
    "Balanced": 18,
    "Fast Food": 9,
    "Junk Food": 7,
    "Dessert": 4,
    "Sugary Beverage": 3
  },
  spending_trends: [
    { month: "2026-01", spend: 3200.00, orders: 8 },
    { month: "2026-02", spend: 4100.00, orders: 11 },
    { month: "2026-03", spend: 3800.00, orders: 9 },
    { month: "2026-04", spend: 2900.00, orders: 7 },
    { month: "2026-05", spend: 4450.00, orders: 11 }
  ],
  weekly_insights: {
    weekday_spend: 7820.00,
    weekday_orders: 24,
    weekday_health_score: 78,
    weekend_spend: 10630.00,
    weekend_orders: 22,
    weekend_health_score: 62,
    binge_difference: 16
  },
  top_restaurants: [
    { name: "Meghana Foods", orders: 12, spend: 5400.00 },
    { name: "Corner House Ice Creams", orders: 6, spend: 1800.00 },
    { name: "Truffles", orders: 8, spend: 3600.00 },
    { name: "Leon Grill", orders: 5, spend: 2200.00 },
    { name: "EatFit", orders: 7, spend: 2450.00 }
  ],
  top_dishes: [
    { name: "Chicken Tikka", count: 10, categories: ["Healthy", "High Protein"] },
    { name: "Death By Chocolate", count: 4, categories: ["Dessert", "Junk Food"] },
    { name: "Paneer Tikka Roll", count: 6, categories: ["Balanced", "Protein"] },
    { name: "Veg Hakka Noodles", count: 5, categories: ["Fast Food"] },
    { name: "Salad Bowl", count: 7, categories: ["Healthy"] }
  ],
  health_score_breakdown: {
    score: 72,
    positive_factors: [
      "Healthy meals represent 65% of your food items",
      "Low sugary beverage intake frequency (only 6.5% of orders)",
      "Strong protein inclusion with a Protein Score of 64/100"
    ],
    negative_factors: [
      "Fast food represents 19.5% of your total items",
      "Weekend binge drops your score by 16 points compared to weekdays",
      "Late-night ordering behavior detected (18.5% of orders placed after 10 PM)"
    ]
  },
  late_night_percentage: 18.5,
  weekend_binge_score: 40,
  most_ordered_category: "Balanced",
  orders_list: [
    {
      order_id: "sw_109283",
      source: "Swiggy",
      restaurant_name: "Meghana Foods",
      order_date: "2026-06-20",
      order_time: "21:12",
      order_total: 480.00,
      items: [
        { name: "Chicken Tikka", quantity: 1, categories: ["Healthy", "High Protein"] },
        { name: "Lime Soda", quantity: 1, categories: ["Sugary Beverage"] }
      ]
    },
    {
      order_id: "zo_482910",
      source: "Zomato",
      restaurant_name: "EatFit",
      order_date: "2026-06-18",
      order_time: "13:20",
      order_total: 320.00,
      items: [
        { name: "Salad Bowl", quantity: 1, categories: ["Healthy"] },
        { name: "Buttermilk", quantity: 1, categories: ["Healthy"] }
      ]
    },
    {
      order_id: "sw_108271",
      source: "Swiggy",
      restaurant_name: "Corner House Ice Creams",
      order_date: "2026-06-14",
      order_time: "22:45",
      order_total: 380.00,
      items: [
        { name: "Death By Chocolate", quantity: 1, categories: ["Dessert", "Junk Food"] }
      ]
    },
    {
      order_id: "zo_481230",
      source: "Zomato",
      restaurant_name: "Truffles",
      order_date: "2026-06-12",
      order_time: "20:10",
      order_total: 540.00,
      items: [
        { name: "Cheese Burger", quantity: 1, categories: ["Fast Food"] },
        { name: "French Fries", quantity: 1, categories: ["Fast Food", "Junk Food"] }
      ]
    },
    {
      order_id: "sw_107621",
      source: "Swiggy",
      restaurant_name: "Imperio Restaurant",
      order_date: "2026-06-08",
      order_time: "23:15",
      order_total: 620.00,
      items: [
        { name: "Butter Chicken", quantity: 1, categories: ["Junk Food", "Protein"] },
        { name: "Butter Naan", quantity: 2, categories: ["Junk Food"] }
      ]
    }
  ]
};

const SUGGESTED_PROMPTS = [
  "Summarize my top health insights.",
  "Why is my health score lower on weekends?",
  "How did the rules engine calculate my Protein Score?",
  "Which menu swaps are recommended for my fast food habits?"
];

const EMPTY_PROFILE = {
  total_spend: 0,
  total_orders: 0,
  avg_order_value: 0,
  health_score: null,
  protein_score: null,
  top_restaurants: [],
  top_dishes: [],
  spending_trends: [],
  weekly_insights: null,
  orders_list: [],
  category_distribution: {},
  late_night_percentage: null,
  healthy_unhealthy_ratio: null,
  most_ordered_category: "",
  health_score_breakdown: null
};

const computeProfileFromOrders = (orders: any[]) => {
  if (!orders || orders.length === 0) return EMPTY_PROFILE;

  let total_spend = 0;
  let total_orders = orders.length;
  let total_classified_items = 0;
  let sum_health_score = 0;
  let protein_items_count = 0;

  const category_distribution: Record<string, number> = {};
  const restaurant_spend: Record<string, number> = {};
  const restaurant_orders: Record<string, number> = {};
  const dish_counts: Record<string, { count: number; categories: string[] }> = {};
  const monthly_data: Record<string, { spend: number; orders: number }> = {};

  let late_night_orders = 0;
  let weekend_orders = 0;
  let weekend_health_sum = 0;
  let weekend_health_count = 0;
  let weekday_orders = 0;
  let weekday_health_sum = 0;
  let weekday_health_count = 0;

  let total_healthy_count = 0;
  let total_unhealthy_count = 0;

  orders.forEach(order => {
    const spend = parseFloat(order.order_total) || 0;
    total_spend += spend;

    // Monthly spend
    const month = order.order_date ? order.order_date.substring(0, 7) : null;
    if (month) {
      if (!monthly_data[month]) {
        monthly_data[month] = { spend: 0, orders: 0 };
      }
      monthly_data[month].spend += spend;
      monthly_data[month].orders += 1;
    }

    // Restaurant grouping
    const restName = order.restaurant_name || "Unknown Restaurant";
    restaurant_spend[restName] = (restaurant_spend[restName] || 0) + spend;
    restaurant_orders[restName] = (restaurant_orders[restName] || 0) + 1;

    // Check Late Night (10 PM to 4 AM)
    if (order.order_time) {
      try {
        const hour = parseInt(order.order_time.split(":")[0], 10);
        if (hour >= 22 || hour < 4) {
          late_night_orders += 1;
        }
      } catch (e) {}
    }

    // Check Weekend vs Weekday
    let isWeekend = false;
    if (order.order_date) {
      try {
        const day = new Date(order.order_date).getDay();
        isWeekend = (day === 0 || day === 6); // Sunday = 0, Saturday = 6
      } catch (e) {}
    }

    if (isWeekend) {
      weekend_orders += 1;
    } else {
      weekday_orders += 1;
    }

    // Items
    (order.items || []).forEach((item: any) => {
      const qty = parseInt(item.quantity, 10) || 1;
      const name = item.name || "";
      const classif = item.classification;

      // Count dishes
      if (!dish_counts[name]) {
        dish_counts[name] = { count: 0, categories: item.categories || [] };
      }
      dish_counts[name].count += qty;

      if (classif) {
        const itemScore = parseFloat(classif.health_score);
        if (!isNaN(itemScore)) {
          total_classified_items += qty;
          sum_health_score += itemScore * qty;
          
          if (isWeekend) {
            weekend_health_sum += itemScore * qty;
            weekend_health_count += qty;
          } else {
            weekday_health_sum += itemScore * qty;
            weekday_health_count += qty;
          }
        }

        // Protein Score calculation
        const isProtein = (classif.protein_level === "High" || 
                           classif.protein_level === "Moderate" || 
                           (classif.dietary_tags || []).includes("High Protein"));
        if (isProtein) {
          protein_items_count += qty;
        }

        // Healthy vs Unhealthy ratio count
        const cat = classif.health_category;
        if (cat === "Healthy" || cat === "Moderately Healthy") {
          total_healthy_count += qty;
        } else if (cat === "Junk Food" || cat === "Super Junk Food") {
          total_unhealthy_count += qty;
        }

        // Category distribution
        const group = classif.food_group || "Other";
        category_distribution[group] = (category_distribution[group] || 0) + qty;
      }
    });
  });

  const avg_order_value = total_orders > 0 ? Math.round((total_spend / total_orders) * 100) / 100 : 0;
  const health_score = total_classified_items > 0 ? Math.round(sum_health_score / total_classified_items) : null;
  
  const total_items_count = Object.values(dish_counts).reduce((acc, d) => acc + d.count, 0);
  const protein_score = total_items_count > 0 ? Math.round((protein_items_count / total_items_count) * 100) : null;

  const ratio_sum = total_healthy_count + total_unhealthy_count;
  const healthy_ratio = ratio_sum > 0 ? Math.round((total_healthy_count / ratio_sum) * 100) : 50;
  const unhealthy_ratio = ratio_sum > 0 ? (100 - healthy_ratio) : 50;

  const spending_trends = Object.entries(monthly_data)
    .map(([month, data]) => ({ month, spend: data.spend, orders: data.orders }))
    .sort((a, b) => a.month.localeCompare(b.month));

  const top_restaurants = Object.entries(restaurant_orders)
    .map(([name, ordersCount]) => ({
      name,
      orders: ordersCount,
      spend: restaurant_spend[name] || 0
    }))
    .sort((a, b) => b.orders - a.orders)
    .slice(0, 5);

  const top_dishes = Object.entries(dish_counts)
    .map(([name, data]) => ({
      name,
      count: data.count,
      categories: data.categories
    }))
    .sort((a, b) => b.count - a.count)
    .slice(0, 5);

  const late_night_percentage = total_orders > 0 ? Math.round((late_night_orders / total_orders) * 1000) / 10 : 0;

  const weekend_avg = weekend_health_count > 0 ? Math.round(weekend_health_sum / weekend_health_count) : null;
  const weekday_avg = weekday_health_count > 0 ? Math.round(weekday_health_sum / weekday_health_count) : null;

  const positive_factors: string[] = [];
  const negative_factors: string[] = [];

  if (health_score && health_score >= 70) {
    positive_factors.push(`Excellent health score of ${health_score}/100 based on your food choices`);
  }
  if (healthy_ratio >= 60) {
    positive_factors.push(`Healthy meals represent ${healthy_ratio}% of your ordered items`);
  }
  if (protein_score && protein_score >= 50) {
    positive_factors.push(`Strong protein inclusion with a Protein Score of ${protein_score}/100`);
  }

  if (health_score && health_score < 50) {
    negative_factors.push(`Health score of ${health_score}/100 indicates opportunity for nutrition improvements`);
  }
  if (late_night_percentage >= 15) {
    negative_factors.push(`Late-night ordering behavior detected (${late_night_percentage}% of orders placed after 10 PM)`);
  }
  if (weekday_avg && weekend_avg && weekday_avg > weekend_avg + 5) {
    negative_factors.push(`Weekend binge drops your score by ${weekday_avg - weekend_avg} points compared to weekdays`);
  }

  if (positive_factors.length === 0) {
    positive_factors.push("Ingesting clean orders history...");
  }
  if (negative_factors.length === 0) {
    negative_factors.push("No severe negative factors detected yet.");
  }

  const health_score_breakdown = {
    score: health_score || 0,
    positive_factors,
    negative_factors
  };

  return {
    total_spend,
    total_orders,
    avg_order_value,
    health_score,
    protein_score,
    healthy_unhealthy_ratio: {
      healthy: healthy_ratio,
      unhealthy: unhealthy_ratio
    },
    category_distribution,
    spending_trends,
    weekly_insights: {
      weekday_spend: Object.values(monthly_data).reduce((acc, m) => acc + m.spend, 0) * (weekday_orders / (weekday_orders + weekend_orders || 1)),
      weekday_orders,
      weekday_health_score: weekday_avg || 0,
      weekend_spend: Object.values(monthly_data).reduce((acc, m) => acc + m.spend, 0) * (weekend_orders / (weekday_orders + weekend_orders || 1)),
      weekend_orders,
      weekend_health_score: weekend_avg || 0,
      binge_difference: weekday_avg && weekend_avg ? Math.max(0, weekday_avg - weekend_avg) : 0
    },
    top_restaurants,
    top_dishes,
    health_score_breakdown,
    late_night_percentage,
    weekend_binge_score: weekend_avg || 0,
    most_ordered_category: Object.entries(category_distribution).sort((a,b) => b[1] - a[1])[0]?.[0] || "",
    orders_list: orders
  };
};

export default function Dashboard() {
  const [profile, setProfile] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<"dashboard" | "orders" | "chatbot">("dashboard");
  const [uploadText, setUploadText] = useState("");
  const [dragActive, setDragActive] = useState(false);
  const [openaiConfigured, setOpenaiConfigured] = useState(false);

  // Gmail OAuth and status states
  const { data: session } = useSession();
  const [gmailConnected, setGmailConnected] = useState(false);
  const [checkingGmail, setCheckingGmail] = useState(true);
  const [gmailError, setGmailError] = useState<string | null>(null);
  const [gmailWarning, setGmailWarning] = useState<string | null>(null);

  const [orderEmails, setOrderEmails] = useState<any[]>([]);
  const [loadingEmails, setLoadingEmails] = useState(false);
  const [orders, setOrders] = useState<any[]>([]);
  const [loadingOrders, setLoadingOrders] = useState(false);

  const displayProfile = profile ?? computeProfileFromOrders(orders);

  // Count items by status for progress tracking
  let totalItemsCount = 0;
  let pendingItemsCount = 0;
  let completedItemsCount = 0;
  let failedItemsCount = 0;

  orders.forEach(order => {
    (order.items || []).forEach((item: any) => {
      const qty = parseInt(item.quantity, 10) || 1;
      totalItemsCount += qty;
      const status = item.status || (item.classification && item.classification.status) || "Pending";
      if (status === "Pending") {
        pendingItemsCount += qty;
      } else if (status === "Completed") {
        completedItemsCount += qty;
      } else if (status === "Failed") {
        failedItemsCount += qty;
      }
    });
  });

  const isAnalyzing = orders.length > 0 && pendingItemsCount > 0;
  const completedOrFailedCount = totalItemsCount - pendingItemsCount;
  const analysisProgress = totalItemsCount > 0 ? Math.round((completedOrFailedCount / totalItemsCount) * 100) : 0;

  // Auto-polling when analysis is in progress
  useEffect(() => {
    if (!isAnalyzing) return;

    const interval = setInterval(() => {
      loadOrders();
      loadOrderEmails();
    }, 3000);

    return () => clearInterval(interval);
  }, [isAnalyzing]);

  const loadOrders = async () => {
    if (!session?.user?.email) return;
    setLoadingOrders(true);
    try {
      const response = await fetch(`${API_BASE}/api/orders`, {
        headers: {
          "X-User-Email": session.user.email,
        },
      });
      if (response.ok) {
        const data = await response.json();
        setOrders(data);
      }
    } catch (e) {
      console.error("Failed to load orders", e);
    } finally {
      setLoadingOrders(false);
    }
  };

  const handleImportComplete = () => {
    loadOrderEmails();
    loadOrders();
  };

  const loadOrderEmails = async () => {
    if (!session?.user?.email) return;
    setLoadingEmails(true);
    try {
      const response = await fetch(`${API_BASE}/api/gmail/order-emails`, {
        headers: {
          "X-User-Email": session.user.email,
        },
      });
      if (response.ok) {
        const data = await response.json();
        setOrderEmails(data);
      }
    } catch (e) {
      console.error("Failed to load order emails", e);
    } finally {
      setLoadingEmails(false);
    }
  };

  const checkGmailStatus = async () => {
    if (!session?.user?.email) return;
    try {
      const response = await fetch(`${API_BASE}/api/gmail/status`, {
        headers: {
          "X-User-Email": session.user.email,
        },
      });
      if (response.ok) {
        const data = await response.json();
        setGmailConnected(data.connected);
      }
    } catch (e) {
      console.error("Failed to check Gmail status", e);
    } finally {
      setCheckingGmail(false);
    }
  };

  useEffect(() => {
    if (session?.user?.email) {
      checkGmailStatus();
      loadOrderEmails();
      loadOrders();
    } else {
      setCheckingGmail(false);
    }
  }, [session]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const params = new URLSearchParams(window.location.search);
      const gmailParam = params.get("gmail");
      if (gmailParam === "connected") {
        setGmailConnected(true);
        window.history.replaceState({}, document.title, window.location.pathname);
      } else if (gmailParam === "mismatch") {
        setGmailConnected(true);
        const gmailEmail = params.get("gmail_email") || "a different email";
        setGmailWarning(
          `You connected a different Gmail account (${gmailEmail}). Please connect the Gmail account used for your Swiggy and Zomato orders. Order analysis may be incomplete if the accounts do not match.`
        );
        window.history.replaceState({}, document.title, window.location.pathname);
      } else if (gmailParam === "error") {
        const msg = params.get("message") || "unknown_error";
        setGmailError(`Gmail connection failed: ${msg}`);
        window.history.replaceState({}, document.title, window.location.pathname);
      }
    }
  }, []);
  
  // Table search & paging
  const [searchTerm, setSearchTerm] = useState("");
  const [currentPage, setCurrentPage] = useState(1);
  const itemsPerPage = 8;
  
  // Chat state
  const [chatInput, setChatInput] = useState("");
  const [chatHistory, setChatHistory] = useState<Array<{ role: string; content: string }>>([]);
  const [chatLoading, setChatLoading] = useState(false);
  const chatBottomRef = useRef<HTMLDivElement>(null);

  // Sync scroll of chat window
  useEffect(() => {
    chatBottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [chatHistory, chatLoading]);

  // Check backend config
  useEffect(() => {
    fetch(`${API_BASE}/`)
      .then((res) => res.json())
      .then((data) => {
        if (data.openai_configured) {
          setOpenaiConfigured(true);
        }
      })
      .catch(() => {});
      
    const cached = localStorage.getItem("habitbite_profile");
    if (cached) {
      try {
        setProfile(JSON.parse(cached));
      } catch (e) {
        localStorage.removeItem("habitbite_profile");
      }
    }
  }, []);

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      await uploadFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files[0]) {
      await uploadFile(e.target.files[0]);
    }
  };

  const uploadFile = async (file: File) => {
    setLoading(true);
    setError(null);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const response = await fetch(`${API_BASE}/api/upload`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "Failed to parse history data.");
      }

      const data = await response.json();
      setProfile(data);
      localStorage.setItem("habitbite_profile", JSON.stringify(data));
      setChatHistory([]);
    } catch (err: any) {
      setError(err.message || "An error occurred while uploading file.");
    } finally {
      setLoading(false);
    }
  };

  const handleTextUpload = async () => {
    if (!uploadText.trim()) return;
    setLoading(true);
    setError(null);

    const formData = new FormData();
    formData.append("text", uploadText);

    try {
      const response = await fetch(`${API_BASE}/api/upload`, {
        method: "POST",
        body: formData,
      });

      if (!response.ok) {
        const errData = await response.json();
        throw new Error(errData.detail || "Failed to process text input.");
      }

      const data = await response.json();
      setProfile(data);
      localStorage.setItem("habitbite_profile", JSON.stringify(data));
      setChatHistory([]);
    } catch (err: any) {
      setError(err.message || "Could not parse copy-pasted text. Make sure restaurant name, order details, and item lines are present.");
    } finally {
      setLoading(false);
    }
  };

  const handleLoadMock = () => {
    setLoading(true);
    setTimeout(() => {
      setProfile(MOCK_PROFILE);
      localStorage.setItem("habitbite_profile", JSON.stringify(MOCK_PROFILE));
      setChatHistory([]);
      setLoading(false);
    }, 800);
  };

  const handleClearData = () => {
    setProfile(null);
    localStorage.removeItem("habitbite_profile");
    setChatHistory([]);
  };

  const sendChatMessage = async (msgText: string) => {
    if (!msgText.trim()) return;
    
    const updatedHistory = [...chatHistory, { role: "user", content: msgText }];
    setChatHistory(updatedHistory);
    setChatInput("");
    setChatLoading(true);

    try {
      const response = await fetch(`${API_BASE}/api/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: updatedHistory,
          profile: displayProfile
        }),
      });

      if (!response.ok) {
        throw new Error("Chat assistant failed to respond.");
      }

      const data = await response.json();
      setChatHistory([...updatedHistory, { role: "assistant", content: data.response }]);
    } catch (err: any) {
      setChatHistory([...updatedHistory, { role: "assistant", content: "Sorry, I had an error consulting my health database." }]);
    } finally {
      setChatLoading(false);
    }
  };

  // Filter and paging
  const filteredOrders = orders.filter((order: any) => {
    const search = searchTerm.toLowerCase();
    const matchesRest = order.restaurant_name?.toLowerCase().includes(search);
    const matchesItems = order.items?.some((item: any) => 
      (item.name || "").toLowerCase().includes(search)
    );
    return matchesRest || matchesItems;
  }) || [];

  const totalPages = Math.ceil(filteredOrders.length / itemsPerPage);
  const paginatedOrders = filteredOrders.slice(
    (currentPage - 1) * itemsPerPage,
    currentPage * itemsPerPage
  );

  // SVG doughnut chart slice computation
  const getDoughnutSlices = () => {
    if (!displayProfile || !displayProfile.category_distribution) return [];
    const dist = displayProfile.category_distribution;
    const total = Object.values(dist).reduce((a: any, b: any) => a + b, 0) as number;
    if (total === 0) return [];
    
    const categories = ["Healthy", "High Protein", "Protein", "Balanced", "Fast Food", "Junk Food", "Dessert", "Sugary Beverage"];
    const colors = ["#10b981", "#059669", "#3b82f6", "#60a5fa", "#f59e0b", "#d97706", "#f43f5e", "#e11d48"];
    
    let currentAngle = 0;
    return categories.map((cat, idx) => {
      const count = dist[cat] || 0;
      if (count === 0) return null;
      const percentage = Math.round((count / total) * 100);
      const angle = (count / total) * 360;
      const slice = {
        category: cat,
        percentage,
        color: colors[idx],
        startAngle: currentAngle,
        endAngle: currentAngle + angle
      };
      currentAngle += angle;
      return slice;
    }).filter(Boolean) as any[];
  };

  const getAreaChartPath = () => {
    if (!displayProfile || !displayProfile.spending_trends || displayProfile.spending_trends.length < 2) return { area: "", line: "", points: [] };
    
    const trends = displayProfile.spending_trends;
    const width = 500;
    const height = 180;
    const padding = 35;
    
    const maxSpend = Math.max(...trends.map((t: any) => t.spend), 100);
    
    const points = trends.map((t: any, idx: number) => {
      const x = padding + (idx / (trends.length - 1)) * (width - padding * 2);
      const y = height - padding - (t.spend / maxSpend) * (height - padding * 2);
      return { x, y };
    });
    
    const linePath = `M ${points.map((p: any) => `${p.x} ${p.y}`).join(" L ")}`;
    const areaPath = `${linePath} L ${points[points.length - 1].x} ${height - padding} L ${points[0].x} ${height - padding} Z`;
    
    return { area: areaPath, line: linePath, points };
  };

  const getCategoryColor = (cat: string) => {
    const c = cat.toLowerCase();
    if (c.includes("healthy") || c.includes("high protein") || c.includes("protein")) {
      return "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20";
    }
    if (c.includes("balanced")) {
      return "bg-blue-500/10 text-blue-400 border border-blue-500/20";
    }
    if (c.includes("fast food") || c.includes("junk")) {
      return "bg-amber-500/10 text-amber-400 border border-amber-500/20";
    }
    if (c.includes("dessert") || c.includes("beverage") || c.includes("sugary")) {
      return "bg-rose-500/10 text-rose-400 border border-rose-500/20";
    }
    return "bg-zinc-500/10 text-zinc-400 border border-zinc-500/20";
  };

  return (
    <div className="flex-1 flex flex-col min-h-screen text-slate-100 bg-[#060608]">
      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-white/5 bg-[#060608]/85 backdrop-blur-md">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="h-9 w-9 rounded-lg bg-violet-600 flex items-center justify-center font-bold text-xl tracking-tight text-white shadow-[0_0_15px_rgba(139,92,246,0.5)]">
              HB
            </div>
            <div>
              <span className="font-bold text-lg tracking-tight text-white">Habit<span className="text-violet-400">Bite</span></span>
              <span className="ml-2 px-1.5 py-0.5 rounded text-[10px] font-semibold bg-violet-500/10 text-violet-300 border border-violet-500/25">HEALTH INDEX</span>
            </div>
          </div>
          
          <div className="flex items-center gap-4">
            {!openaiConfigured && (
              <div className="hidden sm:flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs bg-amber-500/10 text-amber-400 border border-amber-500/20">
                <AlertCircle className="h-3.5 w-3.5" />
                Explainability Demo
              </div>
            )}
            
            {profile && (
              <button 
                onClick={handleClearData}
                className="text-xs text-slate-400 hover:text-slate-200 transition-colors py-1.5 px-3 border border-white/10 rounded-md hover:bg-white/5 cursor-pointer"
              >
                Clear History
              </button>
            )}

            <UserProfile />
          </div>
        </div>
      </header>

      {/* Main Container */}
      <main className="flex-1 mx-auto max-w-7xl w-full px-4 sm:px-6 lg:px-8 py-8 flex flex-col justify-start">
        {/* Gmail warning and error displays */}
        {gmailWarning && (
          <div className="mb-6 p-4 rounded-xl bg-amber-500/10 border border-amber-500/20 text-amber-400 text-xs flex items-start gap-3 animate-in fade-in slide-in-from-top-2 duration-300">
            <AlertCircle className="h-5 w-5 shrink-0 text-amber-400" />
            <div>
              <p className="font-semibold mb-0.5">Gmail Account Mismatch</p>
              <p>{gmailWarning}</p>
            </div>
          </div>
        )}

        {gmailError && (
          <div className="mb-6 p-4 rounded-xl bg-rose-500/10 border border-rose-500/20 text-rose-400 text-xs flex items-start gap-3 animate-in fade-in slide-in-from-top-2 duration-300">
            <AlertCircle className="h-5 w-5 shrink-0 text-rose-400" />
            <div>
              <p className="font-semibold mb-0.5">Connection Error</p>
              <p>{gmailError}</p>
            </div>
          </div>
        )}

        {/* Gmail Connection Card */}
        <div className="glass-panel p-6 border border-white/10 shadow-[0_0_20px_rgba(139,92,246,0.05)] flex flex-col md:flex-row md:items-center justify-between gap-6 mb-6">
          <div className="space-y-2 max-w-2xl text-left">
            <div className="flex items-center gap-2">
              <div className="h-8 w-8 rounded-lg bg-violet-500/10 border border-violet-500/20 flex items-center justify-center">
                <Mail className="h-4.5 w-4.5 text-violet-400" />
              </div>
              <h3 className="font-bold text-base text-white">Gmail Integration</h3>
            </div>
            <p className="text-xs text-slate-300">
              Connect the Gmail account used for your Swiggy and Zomato orders.
            </p>
            <p className="text-[11px] text-slate-500 italic">
              For accurate order analysis, please connect the same Gmail account that receives your Swiggy and Zomato order confirmations.
            </p>
          </div>
          <div className="shrink-0 self-start md:self-center">
            <ConnectGmailButton 
              isConnected={gmailConnected} 
              isChecking={checkingGmail} 
              onStatusChange={setGmailConnected}
            />
          </div>
        </div>

        {/* Order Email Discovery Section */}
        {gmailConnected && (
          <div className="mb-8 space-y-4 text-left">
            <div>
              <h3 className="text-base font-bold text-white">Order Email Discovery</h3>
              <p className="text-xs text-slate-400">Import Swiggy and Zomato order emails from Gmail.</p>
            </div>
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
              <div className="lg:col-span-1">
                <OrderEmailImportCard onImportComplete={handleImportComplete} />
              </div>
              <div className="lg:col-span-2">
                <OrderEmailTable emails={orderEmails} loading={loadingEmails} />
              </div>
            </div>
          </div>
        )}

        {!profile && orders.length === 0 ? (
          // Upload & import view inside protected dashboard
          <div className="max-w-3xl w-full mx-auto py-12 flex flex-col items-center justify-center text-center">
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-white max-w-2xl leading-tight">
              Audit Your Diet, <span className="bg-linear-to-r from-violet-400 via-purple-400 to-emerald-400 bg-clip-text text-transparent">No Hallucinations</span>
            </h1>
            <p className="mt-4 text-base text-slate-400 max-w-xl leading-relaxed">
              Upload your Swiggy or Zomato order files, or paste copy-pasted order receipts. Our engine runs a verified nutritionist audit on your delivery habits.
            </p>

            {/* Drag and Drop Card */}
            <div 
              onDragEnter={handleDrag}
              onDragOver={handleDrag}
              onDragLeave={handleDrag}
              onDrop={handleDrop}
              className={`w-full mt-10 p-8 rounded-2xl glass-panel border transition-all ${
                dragActive ? "border-violet-500 bg-violet-600/5" : "border-white/10"
              }`}
            >
              <div className="flex flex-col items-center justify-center">
                <div className="h-12 w-12 rounded-full bg-violet-500/10 flex items-center justify-center border border-violet-500/25">
                  <Upload className="h-6 w-6 text-violet-400 animate-pulse" />
                </div>
                <h3 className="mt-4 text-base font-semibold text-white">Drag & drop files here</h3>
                <p className="mt-1.5 text-xs text-slate-400">Supports Zomato/Swiggy order exports in .json and .csv format</p>
                <div className="mt-5 flex items-center justify-center gap-4">
                  <label className="cursor-pointer text-xs font-semibold py-2 px-4 rounded-lg bg-violet-600 hover:bg-violet-700 text-white transition-all shadow-md">
                    Choose File
                    <input type="file" className="hidden" accept=".json,.csv" onChange={handleFileChange} />
                  </label>
                  
                  <button 
                    onClick={handleLoadMock}
                    className="text-xs font-semibold py-2 px-4 rounded-lg border border-white/10 text-slate-300 hover:bg-white/5 hover:text-white transition-all cursor-pointer"
                  >
                    Load Demo Score
                  </button>
                </div>
              </div>
            </div>

            {/* Clipboard Paste Area */}
            <div className="w-full mt-6 rounded-2xl glass-panel p-6 text-left">
              <div className="flex items-center gap-2 mb-3">
                <FileText className="h-4.5 w-4.5 text-violet-400" />
                <span className="font-semibold text-sm text-white">Paste Order History Text</span>
              </div>
              <p className="text-xs text-slate-400 mb-4 leading-relaxed">
                Copy text from your Swiggy or Zomato orders history. We extract outlet names, order details, and items to perform evaluations.
              </p>
              <textarea 
                value={uploadText}
                onChange={(e) => setUploadText(e.target.value)}
                placeholder="Empire Restaurant&#10;ORDER #153925010291 | Sun, Jun 14, 2026, 09:12 PM&#10;1 x Chicken Tikka - ₹280.00&#10;Total paid: ₹280.00"
                className="w-full h-32 rounded-xl bg-black/40 border border-white/10 p-3 text-sm text-slate-300 placeholder-slate-600 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 resize-none font-mono"
              />
              <div className="mt-3 flex justify-end">
                <button 
                  onClick={handleTextUpload}
                  disabled={!uploadText.trim() || loading}
                  className="flex items-center gap-1.5 text-xs font-semibold py-2 px-4 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white transition-all disabled:opacity-50 cursor-pointer"
                >
                  {loading ? <RefreshCw className="h-3 w-3 animate-spin" /> : <Sparkles className="h-3 w-3" />}
                  Audit History
                </button>
              </div>
            </div>
            
            {loading && (
              <div className="mt-8 flex flex-col items-center gap-3">
                <RefreshCw className="h-6 w-6 text-violet-400 animate-spin" />
                <span className="text-sm text-slate-400">Running nutritionist rules engine evaluations...</span>
              </div>
            )}

            {error && (
              <div className="mt-6 p-4 rounded-xl bg-rose-500/10 text-rose-400 border border-rose-500/20 text-sm max-w-lg">
                {error}
              </div>
            )}
          </div>
        ) : (
          // Dashboard Analytics View
          <div className="flex flex-col gap-6">
            
            {/* Top Navigation */}
            <div className="flex items-center justify-between border-b border-white/5 pb-4">
              <div className="flex gap-2 p-0.5 rounded-lg bg-white/5 border border-white/5">
                {(["dashboard", "orders", "chatbot"] as const).map((tab) => (
                  <button
                    key={tab}
                    onClick={() => setActiveTab(tab)}
                    className={`py-1.5 px-4 rounded-md text-xs font-medium capitalize transition-all cursor-pointer ${
                      activeTab === tab 
                        ? "bg-violet-600 text-white shadow-md" 
                        : "text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    {tab === "chatbot" ? "AI Diet Coach" : tab}
                  </button>
                ))}
              </div>
              <div className="text-xs text-slate-400">
                Audited <span className="text-violet-400 font-semibold">{displayProfile.total_orders}</span> orders
              </div>
            </div>

            {activeTab === "dashboard" && (
              isAnalyzing ? (
                /* Premium "Analyzing your meals..." state */
                <div className="glass-panel p-8 sm:p-12 border border-white/10 shadow-[0_0_30px_rgba(139,92,246,0.1)] flex flex-col items-center justify-center text-center gap-6 max-w-2xl mx-auto my-8 rounded-2xl animate-fade-in">
                  <div className="relative h-24 w-24 flex items-center justify-center">
                    {/* Glowing spinning ring */}
                    <div className="absolute inset-0 rounded-full border-4 border-violet-500/10 border-t-violet-500 animate-spin" />
                    {/* Inner pulsing orb */}
                    <div className="h-16 w-16 rounded-full bg-violet-600/20 border border-violet-500/30 flex items-center justify-center animate-pulse">
                      <Sparkles className="h-8 w-8 text-violet-400" />
                    </div>
                  </div>
                  
                  <div className="space-y-2">
                    <h2 className="text-2xl font-black text-white tracking-tight">Analyzing your meals...</h2>
                    <p className="text-sm text-slate-400 max-w-md mx-auto">
                      We are running our AI classification model on your dishes to compute nutrition profiles and health scores.
                    </p>
                  </div>
                  
                  <div className="w-full max-w-md space-y-2.5">
                    <div className="flex justify-between items-center text-xs font-semibold">
                      <span className="text-slate-400">Analysis Progress</span>
                      <span className="text-violet-400">{completedOrFailedCount} of {totalItemsCount} dishes ({analysisProgress}%)</span>
                    </div>
                    {/* Progress Bar */}
                    <div className="w-full h-2.5 rounded-full bg-white/5 border border-white/10 overflow-hidden">
                      <div 
                        className="h-full bg-linear-to-r from-violet-500 to-purple-500 transition-all duration-500 ease-out shadow-[0_0_10px_rgba(139,92,246,0.5)]"
                        style={{ width: `${analysisProgress}%` }}
                      />
                    </div>
                  </div>

                  <div className="flex flex-col gap-1 items-center text-[10px] text-slate-500 italic mt-2">
                    <span>This page will automatically update once analysis is complete.</span>
                    {failedItemsCount > 0 && (
                      <span className="text-rose-400 font-medium not-italic mt-1">({failedItemsCount} items failed to classify, continuing with others)</span>
                    )}
                  </div>
                </div>
              ) : (
                <div className="flex flex-col gap-6">
                
                {/* KPI Metrics Row */}
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  {/* Total Spend */}
                  <div className="glass-panel glass-panel-hover p-5 flex items-center justify-between">
                    <div>
                      <span className="text-xs font-semibold text-slate-400 tracking-wider">Total Spending</span>
                      <h3 className="text-2xl font-bold mt-1 text-white">₹{displayProfile.total_spend.toLocaleString()}</h3>
                      <span className="text-[10px] text-slate-500">Average: ₹{displayProfile.avg_order_value}</span>
                    </div>
                    <div className="h-10 w-10 rounded-lg bg-violet-500/10 border border-violet-500/20 flex items-center justify-center">
                      <DollarSign className="h-5 w-5 text-violet-400" />
                    </div>
                  </div>

                  {/* Volume */}
                  <div className="glass-panel glass-panel-hover p-5 flex items-center justify-between">
                    <div>
                      <span className="text-xs font-semibold text-slate-400 tracking-wider">Order Volume</span>
                      <h3 className="text-2xl font-bold mt-1 text-white">{displayProfile.total_orders}</h3>
                      <span className="text-[10px] text-slate-500">Swiggy & Zomato combined</span>
                    </div>
                    <div className="h-10 w-10 rounded-lg bg-blue-500/10 border border-blue-500/20 flex items-center justify-center">
                      <Utensils className="h-5 w-5 text-blue-400" />
                    </div>
                  </div>

                  {/* Health Score */}
                  <div className="glass-panel glass-panel-hover p-5 flex items-center justify-between">
                    <div>
                      <span className="text-xs font-semibold text-slate-400 tracking-wider">Health Score</span>
                      <div className="flex items-baseline gap-1 mt-1">
                        <h3 className={`text-2xl font-bold ${
                          displayProfile.health_score !== null
                            ? (displayProfile.health_score >= 70 ? "text-emerald-400" : displayProfile.health_score >= 50 ? "text-amber-400" : "text-rose-400")
                            : "text-slate-400"
                        }`}>{displayProfile.health_score ?? "--"}</h3>
                        <span className="text-xs text-slate-500">/100</span>
                      </div>
                      <span className="text-[10px] text-slate-500">Nutritionist rules engine</span>
                    </div>
                    <div className="relative h-11 w-11 flex items-center justify-center">
                      <svg className="absolute w-full h-full transform -rotate-90">
                        <circle cx="22" cy="22" r="18" stroke="rgba(255,255,255,0.05)" strokeWidth="3.5" fill="none" />
                        <circle cx="22" cy="22" r="18" 
                           stroke={
                             displayProfile.health_score !== null
                               ? (displayProfile.health_score >= 70 ? "#10b981" : displayProfile.health_score >= 50 ? "#f59e0b" : "#f43f5e")
                               : "rgba(255,255,255,0.1)"
                           }
                           strokeWidth="3.5" 
                           fill="none" 
                           strokeDasharray={2 * Math.PI * 18}
                           strokeDashoffset={2 * Math.PI * 18 * (1 - (displayProfile.health_score ?? 0) / 100)}
                        />
                      </svg>
                      <Award className={`h-4.5 w-4.5 ${
                        displayProfile.health_score !== null
                          ? (displayProfile.health_score >= 70 ? "text-emerald-400" : displayProfile.health_score >= 50 ? "text-amber-400" : "text-rose-400")
                          : "text-slate-500"
                      }`} />
                    </div>
                  </div>

                  {/* Protein Score */}
                  <div className="glass-panel glass-panel-hover p-5 flex items-center justify-between">
                    <div>
                      <span className="text-xs font-semibold text-slate-400 tracking-wider">Protein Score</span>
                      <div className="flex items-baseline gap-1 mt-1">
                        <h3 className={`text-2xl font-bold ${
                          displayProfile.protein_score !== null
                            ? (displayProfile.protein_score >= 50 ? "text-emerald-400" : "text-amber-400")
                            : "text-slate-400"
                        }`}>{displayProfile.protein_score ?? "--"}</h3>
                        <span className="text-xs text-slate-500">/100</span>
                      </div>
                      <span className="text-[10px] text-slate-500">Protein inclusion index</span>
                    </div>
                    <div className="h-10 w-10 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center">
                      <Zap className="h-5 w-5 text-emerald-400" />
                    </div>
                  </div>
                </div>

                {/* Score Explainability Breakdown Panel */}
                <div className="glass-panel p-6 border border-white/10 shadow-[0_0_20px_rgba(139,92,246,0.1)]">
                  <div className="flex items-center gap-2 border-b border-white/5 pb-3 mb-4">
                    <Sparkles className="h-5 w-5 text-violet-400" />
                    <div>
                      <h3 className="text-sm font-semibold tracking-wide text-slate-200">Dietary Explainability Breakdown</h3>
                      <p className="text-xs text-slate-500">Understand the direct factors influencing your nutritionist Health Score</p>
                    </div>
                  </div>
                  
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Positive Factors */}
                    <div className="space-y-3">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-emerald-400 block">Positive Factors</span>
                      <ul className="space-y-2.5">
                        {(displayProfile.health_score_breakdown?.positive_factors || []).map((factor: string, i: number) => (
                          <li key={i} className="flex items-start gap-2.5 text-xs text-slate-300">
                            <CheckCircle className="h-4 w-4 text-emerald-400 shrink-0 mt-0.5" />
                            <span>{factor}</span>
                          </li>
                        ))}
                      </ul>
                    </div>

                    {/* Negative Factors */}
                    <div className="space-y-3">
                      <span className="text-[11px] font-bold uppercase tracking-wider text-rose-400 block">Negative Factors</span>
                      <ul className="space-y-2.5">
                        {(displayProfile.health_score_breakdown?.negative_factors || []).map((factor: string, i: number) => (
                          <li key={i} className="flex items-start gap-2.5 text-xs text-slate-300">
                            <AlertCircle className="h-4 w-4 text-rose-400 shrink-0 mt-0.5" />
                            <span>{factor}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  </div>
                </div>

                {/* Visual Analytics Row */}
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
                  
                  {/* Category split doughnut chart */}
                  <div className="glass-panel p-6 flex flex-col justify-between">
                    <div>
                      <h3 className="text-sm font-semibold tracking-wide text-slate-300 mb-1">Food Category Audit</h3>
                      <p className="text-xs text-slate-500">Breakdown of nutritionist tag items</p>
                    </div>
                    
                    <div className="relative flex items-center justify-center my-6 h-40">
                      <svg width="150" height="150" className="transform -rotate-90">
                        {getDoughnutSlices().map((slice, i) => {
                          const r = 50;
                          const circ = 2 * Math.PI * r;
                          const offset = circ * (1 - slice.percentage / 100);
                          const rotation = slice.startAngle;
                          
                          return (
                            <circle
                              key={i}
                              cx="75"
                              cy="75"
                              r={r}
                              fill="none"
                              stroke={slice.color}
                              strokeWidth="15"
                              strokeDasharray={circ}
                              strokeDashoffset={offset}
                              transform={`rotate(${rotation} 75 75)`}
                              className="transition-all duration-500"
                            />
                          );
                        })}
                        <circle cx="75" cy="75" r="38" fill="#111118" />
                      </svg>
                      <div className="absolute flex flex-col items-center text-center">
                        <span className="text-2xl font-black text-white">{displayProfile.health_score ?? "--"}</span>
                        <span className="text-[9px] uppercase tracking-wider text-slate-500 font-bold">Index</span>
                      </div>
                    </div>

                    {/* Legend */}
                    <div className="grid grid-cols-2 gap-x-2 gap-y-1.5 text-[10px] text-slate-400 max-h-24 overflow-y-auto">
                      {getDoughnutSlices().map((slice, i) => (
                        <div key={i} className="flex items-center gap-1.5">
                          <span className="h-2 w-2 rounded-full shrink-0" style={{ backgroundColor: slice.color }} />
                          <span className="truncate">{slice.category} ({slice.percentage}%)</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Monthly Spending Line Chart */}
                  <div className="glass-panel p-6 flex flex-col justify-between lg:col-span-2">
                    <div>
                      <h3 className="text-sm font-semibold tracking-wide text-slate-300 mb-1">Monthly Spending Trend</h3>
                      <p className="text-xs text-slate-500">Wallet spend over time</p>
                    </div>

                    <div className="h-44 w-full mt-4 relative">
                      {displayProfile.spending_trends.length >= 2 ? (
                        <svg viewBox="0 0 500 180" className="w-full h-full" preserveAspectRatio="none">
                          <defs>
                            <linearGradient id="chart-area-grad-ref" x1="0" y1="0" x2="0" y2="1">
                              <stop offset="0%" stopColor="#8b5cf6" stopOpacity="0.25" />
                              <stop offset="100%" stopColor="#8b5cf6" stopOpacity="0.0" />
                            </linearGradient>
                          </defs>

                          {/* Grid Lines */}
                          <line x1="35" y1="35" x2="465" y2="35" stroke="rgba(255,255,255,0.03)" strokeWidth="1" />
                          <line x1="35" y1="75" x2="465" y2="75" stroke="rgba(255,255,255,0.03)" strokeWidth="1" />
                          <line x1="35" y1="115" x2="465" y2="115" stroke="rgba(255,255,255,0.03)" strokeWidth="1" />
                          <line x1="35" y1="145" x2="465" y2="145" stroke="rgba(255,255,255,0.05)" strokeWidth="1.5" />

                          <path d={getAreaChartPath().area} fill="url(#chart-area-grad-ref)" />

                          <path 
                            d={getAreaChartPath().line} 
                            fill="none" 
                            stroke="#8b5cf6" 
                            strokeWidth="2.5" 
                            className="chart-line"
                          />

                          {getAreaChartPath().points?.map((pt: any, i: number) => (
                            <g key={i} className="group cursor-pointer">
                              <circle 
                                cx={pt.x} 
                                cy={pt.y} 
                                r="4" 
                                fill="#8b5cf6" 
                                stroke="#111118" 
                                strokeWidth="1.5" 
                                className="transition-all group-hover:r-6" 
                              />
                              <text 
                                x={pt.x} 
                                y={pt.y - 10} 
                                textAnchor="middle" 
                                className="fill-violet-300 text-[10px] font-bold opacity-0 group-hover:opacity-100 transition-opacity"
                              >
                                ₹{displayProfile.spending_trends[i].spend}
                              </text>
                            </g>
                          ))}
                        </svg>
                      ) : (
                        <div className="flex h-full w-full items-center justify-center text-xs text-slate-500">
                          Timeline trend data loading...
                        </div>
                      )}
                      
                      <div className="flex justify-between px-8 mt-2 text-[10px] text-slate-500 font-bold uppercase">
                        {displayProfile.spending_trends.map((t: any, i: number) => (
                          <span key={i}>{t.month}</span>
                        ))}
                      </div>
                    </div>
                  </div>
                </div>

                {/* Third Row: Insights (Ratios & Binge drops) */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                  
                  {/* Weekend Binge Indicator */}
                  <div className="glass-panel p-6 flex flex-col justify-between">
                    <div>
                      <div className="flex items-center gap-2 mb-1">
                        <Activity className="h-4.5 w-4.5 text-violet-400" />
                        <h3 className="text-sm font-semibold tracking-wide text-slate-300">Binge & Late-Night Indicators</h3>
                      </div>
                      <p className="text-xs text-slate-500">Tracks behavior metrics that reduce score</p>
                    </div>

                    {displayProfile.weekly_insights ? (
                      <>
                        <div className="my-5 space-y-4">
                          {/* Late Night Ordering % */}
                          <div>
                            <div className="flex justify-between text-xs mb-1">
                              <span className="text-slate-400">Late Night Ordering (10 PM - 4 AM)</span>
                              <span className={`font-semibold ${displayProfile.late_night_percentage !== null && displayProfile.late_night_percentage >= 15 ? "text-amber-400" : "text-emerald-400"}`}>
                                {displayProfile.late_night_percentage ?? 0}%
                              </span>
                            </div>
                            <div className="h-2 rounded-full bg-white/5 overflow-hidden">
                              <div 
                                className={`h-full rounded-full ${displayProfile.late_night_percentage !== null && displayProfile.late_night_percentage >= 15 ? "bg-amber-500" : "bg-emerald-500"}`} 
                                style={{ width: `${displayProfile.late_night_percentage ?? 0}%` }} 
                              />
                            </div>
                          </div>

                          {/* Weekend drop */}
                          <div>
                            <div className="flex justify-between text-xs mb-1">
                              <span className="text-slate-400">Weekend Health Drop</span>
                              <span className={`font-semibold ${displayProfile.weekly_insights.binge_difference > 10 ? "text-rose-400" : "text-emerald-400"}`}>
                                -{displayProfile.weekly_insights.binge_difference} pts
                              </span>
                            </div>
                            <div className="h-2 rounded-full bg-white/5 overflow-hidden">
                              <div 
                                className={`h-full rounded-full ${displayProfile.weekly_insights.binge_difference > 10 ? "bg-rose-500" : "bg-emerald-500"}`} 
                                style={{ width: `${Math.min(100, displayProfile.weekly_insights.binge_difference * 5)}%` }} 
                              />
                            </div>
                          </div>
                        </div>

                        <div className="p-3 rounded-lg bg-white/5 border border-white/5 text-[11px] text-slate-400 leading-relaxed">
                          {displayProfile.weekly_insights.binge_difference > 10 ? (
                            <span>
                              ⚠️ Weekend orders drop by <b className="text-rose-400">{displayProfile.weekly_insights.binge_difference} health points</b>. Ensure you swap Sunday fast food for balanced protein meals.
                            </span>
                          ) : (
                            <span>
                              🎉 Clean patterns! Weekends indicate solid choices matching your weekday standards.
                            </span>
                          )}
                        </div>
                      </>
                    ) : (
                      <div className="flex-1 flex items-center justify-center p-6 text-center text-xs text-slate-500">
                        Analytics pending Gmail import/upload
                      </div>
                    )}
                  </div>

                  {/* Healthy vs Unhealthy Ratio gauge */}
                  <div className="glass-panel p-6 flex flex-col justify-between">
                    <div>
                      <h3 className="text-sm font-semibold tracking-wide text-slate-300 mb-1">Healthy vs Unhealthy Ratio</h3>
                      <p className="text-xs text-slate-500">Points-weighted category ratio</p>
                    </div>

                    <div className="my-6 space-y-4">
                      <div className="flex justify-between text-xs text-slate-400">
                        <span>Healthy Items: <b>{displayProfile.healthy_unhealthy_ratio?.healthy || 0}%</b></span>
                        <span>Unhealthy Items: <b>{displayProfile.healthy_unhealthy_ratio?.unhealthy || 0}%</b></span>
                      </div>
                      
                      <div className="h-4 rounded-full bg-rose-500 overflow-hidden flex">
                        <div 
                          className="h-full bg-emerald-500 transition-all"
                          style={{ width: `${displayProfile.healthy_unhealthy_ratio?.healthy || 0}%` }}
                        />
                      </div>
                      
                      <div className="flex justify-between text-[9px] text-slate-500 font-bold uppercase tracking-wider">
                        <span>Clean / Balanced</span>
                        <span>Junk / Fast Food / Sodas</span>
                      </div>
                    </div>

                    <div className="text-[11px] text-slate-500 text-center">
                      Top category: <b className="text-violet-400">{displayProfile.most_ordered_category || "--"}</b>
                    </div>
                  </div>

                  {/* Top Dishes */}
                  <div className="glass-panel p-6 flex flex-col justify-between">
                    <div>
                      <h3 className="text-sm font-semibold tracking-wide text-slate-300 mb-1">Most Ordered Items</h3>
                      <p className="text-xs text-slate-500">Your favorite food delivery dishes</p>
                    </div>

                    <div className="mt-4 space-y-3 flex-1 justify-center flex flex-col">
                      {displayProfile.top_dishes.length > 0 ? (
                        displayProfile.top_dishes.map((dish: any, idx: number) => (
                          <div key={idx} className="flex items-center justify-between text-xs">
                            <div className="flex items-center gap-2 truncate">
                              <span className="text-slate-500 font-bold w-4">{idx + 1}.</span>
                              <span className="text-slate-300 font-medium truncate max-w-27.5">{dish.name}</span>
                            </div>
                            <div className="flex items-center gap-2">
                              {(dish.categories || []).slice(0, 1).map((cat: string, cIdx: number) => (
                                <span key={cIdx} className={`px-2 py-0.5 rounded-sm text-[9px] font-bold uppercase tracking-wider ${
                                  getCategoryColor(cat)
                                }`}>
                                  {cat}
                                </span>
                              ))}
                              <span className="text-violet-400 font-bold">x{dish.count}</span>
                            </div>
                          </div>
                        ))
                      ) : (
                        <div className="flex-1 flex items-center justify-center p-6 text-center text-xs text-slate-500">
                          No items found
                        </div>
                      )}
                    </div>
                  </div>
                  
                </div>
              </div>
            )
          )}

            {activeTab === "orders" && (
              // Order Log Table Tab
              <div className="glass-panel p-6 flex flex-col">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 border-b border-white/5 pb-4 mb-4">
                  <div>
                    <h3 className="text-sm font-semibold tracking-wide text-slate-300">Order Logs</h3>
                    <p className="text-xs text-slate-500">All parsed orders with nutritionist classification tags</p>
                  </div>
                  
                  {/* Search Bar */}
                  <div className="relative">
                    <input 
                      type="text"
                      value={searchTerm}
                      onChange={(e) => {
                        setSearchTerm(e.target.value);
                        setCurrentPage(1);
                      }}
                      placeholder="Search outlet, dish or tag..."
                      className="pl-9 pr-4 py-1.5 rounded-lg bg-black/40 border border-white/10 text-xs text-slate-300 placeholder-slate-600 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500 w-full sm:w-60"
                    />
                    <Search className="absolute left-3 top-2.5 h-3.5 w-3.5 text-slate-500" />
                  </div>
                </div>

                <div className="overflow-x-auto">
                  <table className="w-full text-left border-collapse text-xs">
                    <thead>
                      <tr className="border-b border-white/5 text-slate-500 font-semibold uppercase tracking-wider">
                        <th className="pb-3 pl-2">Outlet</th>
                        <th className="pb-3">Date / Time</th>
                        <th className="pb-3">Source</th>
                        <th className="pb-3">Dishes</th>
                        <th className="pb-3">Total Cost</th>
                        <th className="pb-3 text-right pr-2">Food Classifications</th>
                      </tr>
                    </thead>
                    <tbody>
                      {loadingOrders ? (
                        <tr>
                          <td colSpan={6} className="py-8 text-center text-slate-500">
                            <RefreshCw className="h-5 w-5 animate-spin mx-auto mb-2 text-violet-400" />
                            Loading orders...
                          </td>
                        </tr>
                      ) : paginatedOrders.length > 0 ? (
                        paginatedOrders.map((order: any, idx: number) => (
                          <tr key={idx} className="border-b border-white/5 hover:bg-white/2 transition-colors">
                            <td className="py-4 pl-2 font-semibold text-slate-200">{order.restaurant_name}</td>
                            <td className="py-4 text-slate-400">
                              {order.order_date} <span className="text-[10px] opacity-60 ml-1">({order.order_time})</span>
                            </td>
                            <td className="py-4">
                              <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                order.source === "Swiggy" ? "bg-orange-500/10 text-orange-400 border border-orange-500/20" : "bg-red-500/10 text-red-400 border border-red-500/20"
                              }`}>
                                {order.source}
                              </span>
                            </td>
                            <td className="py-4 text-slate-300 max-w-55 truncate">
                              {order.items.map((it: any) => `${it.quantity}x ${it.name}`).join(", ")}
                            </td>
                            <td className="py-4 text-violet-400 font-bold">₹{order.order_total}</td>
                            <td className="py-4 text-right pr-2">
                              <div className="flex justify-end gap-1.5 flex-wrap max-w-75">
                                {order.items.some((it: any) => it.classification !== null) ? (
                                  <div className="flex flex-col gap-1 items-end w-full">
                                    {order.items.map((it: any, itIdx: number) => {
                                      if (!it.classification) {
                                        return (
                                          <div key={itIdx} className="flex gap-1 items-center justify-end text-[10px] text-slate-500">
                                            <span className="font-medium">{it.name}:</span>
                                            <span className="italic text-slate-600 bg-slate-500/5 px-1.5 py-0.2 rounded text-[9px]">Not Classified</span>
                                          </div>
                                        );
                                      }
                                      return (
                                        <div key={itIdx} className="flex flex-wrap gap-1 justify-end items-center w-full">
                                          <span className="text-[10px] text-slate-400 font-medium">{it.name}:</span>
                                          <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider ${
                                            getCategoryColor(it.classification.health_category)
                                          }`}>
                                            {it.classification.health_category} {it.classification.health_score !== null ? `(${it.classification.health_score})` : ''}
                                          </span>
                                          {it.classification.food_group && (
                                            <span className="px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-zinc-500/10 text-zinc-400 border border-zinc-500/20">
                                              {it.classification.food_group}
                                            </span>
                                          )}
                                          {(it.classification.dietary_tags || []).slice(0, 2).map((tag: string, tIdx: number) => (
                                            <span key={tIdx} className="px-1.5 py-0.5 rounded text-[9px] font-bold uppercase tracking-wider bg-violet-500/10 text-violet-400 border border-violet-500/20">
                                              {tag}
                                            </span>
                                          ))}
                                        </div>
                                      );
                                    })}
                                  </div>
                                ) : (
                                  <span className="text-[11px] text-slate-500 italic">Not Classified</span>
                                )}
                              </div>
                            </td>
                          </tr>
                        ))
                      ) : (
                        <tr>
                          <td colSpan={6} className="py-8 text-center text-slate-500">
                            No orders matching your search queries.
                          </td>
                        </tr>
                      )}
                    </tbody>
                  </table>
                </div>

                {/* Pagination */}
                {totalPages > 1 && (
                  <div className="flex items-center justify-between mt-4 border-t border-white/5 pt-4">
                    <span className="text-xs text-slate-500">
                      Showing Page {currentPage} of {totalPages} ({filteredOrders.length} orders found)
                    </span>
                    <div className="flex gap-2">
                      <button
                        onClick={() => setCurrentPage(prev => Math.max(prev - 1, 1))}
                        disabled={currentPage === 1}
                        className="p-1 border border-white/10 rounded hover:bg-white/5 disabled:opacity-30 disabled:hover:bg-transparent transition-all cursor-pointer"
                      >
                        <ChevronLeft className="h-4 w-4" />
                      </button>
                      <button
                        onClick={() => setCurrentPage(prev => Math.min(prev + 1, totalPages))}
                        disabled={currentPage === totalPages}
                        className="p-1 border border-white/10 rounded hover:bg-white/5 disabled:opacity-30 disabled:hover:bg-transparent transition-all cursor-pointer"
                      >
                        <ChevronRight className="h-4 w-4" />
                      </button>
                    </div>
                  </div>
                )}
              </div>
            )}

            {activeTab === "chatbot" && (
              // AI Chatbot Tab
              <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
                
                {/* Suggestions */}
                <div className="hidden lg:flex flex-col gap-4 lg:col-span-1">
                  <div className="glass-panel p-5 flex flex-col gap-3">
                    <div className="flex items-center gap-2 mb-1">
                      <Sparkles className="h-4 w-4 text-violet-400" />
                      <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-300">Auditor Queries</h4>
                    </div>
                    <p className="text-[11px] text-slate-500 leading-relaxed">
                      Click below to prompt your AI Diet Coach to explain your health metrics:
                    </p>
                    <div className="flex flex-col gap-2 mt-2">
                      {SUGGESTED_PROMPTS.map((prompt, i) => (
                        <button
                          key={i}
                          onClick={() => sendChatMessage(prompt)}
                          disabled={chatLoading}
                          className="text-left text-xs p-2.5 rounded-lg border border-white/5 bg-white/2 text-slate-300 hover:border-violet-500/30 hover:bg-violet-600/5 transition-all font-medium leading-normal disabled:opacity-50 cursor-pointer"
                        >
                          {prompt}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                {/* Main Chat Interface */}
                <div className="glass-panel p-5 flex flex-col h-130 lg:col-span-3">
                  <div className="flex items-center justify-between border-b border-white/5 pb-3 mb-4">
                    <div className="flex items-center gap-2">
                      <div className="h-8 w-8 rounded-full bg-violet-600/10 border border-violet-600/25 flex items-center justify-center">
                        <Sparkles className="h-4 w-4 text-violet-400" />
                      </div>
                      <div>
                        <h4 className="text-xs font-semibold text-white">HabitBite AI Diet Coach</h4>
                        <span className="text-[9px] text-emerald-400 font-semibold flex items-center gap-1">
                          <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" /> Health Score Interpreter
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Message Log */}
                  <div className="flex-1 overflow-y-auto space-y-4 pr-2 mb-4 scrollbar-thin">
                    {chatHistory.length === 0 ? (
                      <div className="flex flex-col items-center justify-center h-full text-center p-6">
                        <Sparkles className="h-8 w-8 text-violet-400 mb-3 animate-bounce" />
                        <h4 className="text-sm font-semibold text-white">Consult your AI Diet Coach</h4>
                        <p className="text-xs text-slate-500 max-w-sm mt-1.5 leading-relaxed">
                          Your coach uses rules-based health audits to explain your scores and suggest menu swaps. No calorie hallucinations allowed.
                        </p>
                        
                        <div className="flex flex-wrap items-center justify-center gap-2 mt-4 lg:hidden">
                          {SUGGESTED_PROMPTS.map((prompt, i) => (
                            <button
                              key={i}
                              onClick={() => sendChatMessage(prompt)}
                              className="text-xs py-1.5 px-3 rounded-full border border-white/10 bg-white/5 text-slate-300 cursor-pointer"
                            >
                              {prompt}
                            </button>
                          ))}
                        </div>
                      </div>
                    ) : (
                      chatHistory.map((msg, i) => (
                        <div 
                          key={i} 
                          className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                        >
                          <div className={`max-w-[85%] rounded-xl p-3.5 text-xs leading-relaxed ${
                            msg.role === "user" 
                              ? "bg-violet-600 text-white" 
                              : "bg-white/4 border border-white/5 text-slate-300"
                          }`}>
                            <span className="font-bold text-[9px] uppercase tracking-wider block mb-1 opacity-60">
                              {msg.role === "user" ? "You" : "Diet Coach"}
                            </span>
                            <div className="whitespace-pre-line font-medium leading-relaxed">{msg.content}</div>
                          </div>
                        </div>
                      ))
                    )}
                    
                    {chatLoading && (
                      <div className="flex justify-start">
                        <div className="max-w-[85%] rounded-xl p-3.5 bg-white/4 border border-white/5 text-slate-400 text-xs">
                          <span className="font-bold text-[9px] uppercase tracking-wider block mb-1 opacity-60">
                            Diet Coach
                          </span>
                          <span className="flex items-center gap-1.5">
                            <RefreshCw className="h-3.5 w-3.5 animate-spin text-violet-400" /> Consultating rules database...
                          </span>
                        </div>
                      </div>
                    )}
                    <div ref={chatBottomRef} />
                  </div>

                  {/* Chat Input form */}
                  <form 
                    onSubmit={(e) => {
                      e.preventDefault();
                      sendChatMessage(chatInput);
                    }}
                    className="flex gap-2"
                  >
                    <input 
                      type="text"
                      value={chatInput}
                      onChange={(e) => setChatInput(e.target.value)}
                      placeholder="Ask the diet coach to explain your score factors..."
                      className="flex-1 px-4 py-2 text-xs rounded-xl bg-black/40 border border-white/10 text-slate-300 placeholder-slate-600 focus:outline-none focus:border-violet-500 focus:ring-1 focus:ring-violet-500"
                    />
                    <button 
                      type="submit"
                      disabled={!chatInput.trim() || chatLoading}
                      className="p-2.5 rounded-xl bg-violet-600 hover:bg-violet-700 text-white transition-all shadow-md disabled:opacity-50 cursor-pointer"
                    >
                      <Send className="h-4 w-4" />
                    </button>
                  </form>
                </div>
              </div>
            )}
            
          </div>
        )}
      </main>
    </div>
  );
}
