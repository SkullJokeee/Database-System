const CONFIG = {
    API_BASE: 'http://127.0.0.1:5000/api'
};

// 日期字符串转为YYYY-MM-DD格式
const formatDate = (dateStr) => {
    if (!dateStr) 
        return '-';
    const date = new Date(dateStr);
    if (isNaN(date.getTime())) 
        return dateStr;
    return date.toISOString().split('T')[0];
};
